import hashlib
import json
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from reqai.application.errors.projects import VersionConflict
from reqai.domain.project import Project
from reqai.domain.requirement import (
    Requirement,
    RequirementAccess,
    RequirementState,
    RequirementSummary,
    RequirementVersion,
)
from reqai.domain.workspace import CursorPosition, Page, WorkspaceRole
from reqai.infrastructure.database.models import (
    MembershipModel,
    ProjectModel,
    RequirementModel,
    RequirementVersionModel,
    UserModel,
    WorkspaceModel,
)


class SqlAlchemyRequirementRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(
        self, project_id: str, creator_id: str, title: str, story: str, context: str
    ) -> Requirement:
        now = datetime.now(UTC)
        requirement_id = str(uuid4())
        version_id = str(uuid4())
        requirement = RequirementModel(
            id=requirement_id,
            project_id=project_id,
            current_version_id=version_id,
            revision=1,
            created_by=creator_id,
            created_at=now,
        )
        version = RequirementVersionModel(
            id=version_id,
            requirement_id=requirement_id,
            number=1,
            title=title,
            story=story,
            context_snapshot=context,
            content_hash=self._content_hash(title, story, context),
            created_by=creator_id,
            created_at=now,
        )
        self._session.add(requirement)
        self._session.flush()
        self._session.add(version)
        self._session.flush()
        email = self._session.scalar(
            select(UserModel.email_normalized).where(UserModel.id == creator_id)
        )
        if email is None:
            raise RuntimeError("Verified author disappeared during requirement creation")
        return Requirement(
            id=requirement.id,
            project_id=requirement.project_id,
            state=RequirementState.DRAFT,
            revision=requirement.revision,
            current_version=self._to_version(version, email),
            created_by=requirement.created_by,
            created_at=requirement.created_at,
        )

    def list_for_project(
        self,
        project_id: str,
        query: str | None,
        state: RequirementState | None,
        limit: int,
        cursor: CursorPosition | None,
    ) -> Page[RequirementSummary]:
        statement = (
            select(RequirementModel, RequirementVersionModel)
            .join(
                RequirementVersionModel,
                RequirementVersionModel.id == RequirementModel.current_version_id,
            )
            .where(RequirementModel.project_id == project_id)
            .order_by(RequirementModel.created_at, RequirementModel.id)
        )
        if query:
            escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern = f"%{escaped}%"
            statement = statement.where(
                or_(
                    RequirementVersionModel.title.ilike(pattern, escape="\\"),
                    RequirementVersionModel.story.ilike(pattern, escape="\\"),
                )
            )
        if state is not None and state is not RequirementState.DRAFT:
            return Page(items=[], next_cursor=None)
        if cursor is not None:
            statement = statement.where(
                or_(
                    RequirementModel.created_at > cursor.created_at,
                    and_(
                        RequirementModel.created_at == cursor.created_at,
                        RequirementModel.id > cursor.id,
                    ),
                )
            )
        rows = self._session.execute(statement.limit(limit + 1)).all()
        has_more = len(rows) > limit
        selected = rows[:limit]
        items = [
            RequirementSummary(
                id=requirement.id,
                project_id=requirement.project_id,
                state=RequirementState.DRAFT,
                revision=requirement.revision,
                version_id=version.id,
                title=version.title,
                story=version.story,
                created_at=requirement.created_at,
            )
            for requirement, version in selected
        ]
        next_cursor = (
            CursorPosition(created_at=selected[-1][0].created_at, id=selected[-1][0].id)
            if has_more and selected
            else None
        )
        return Page(items=items, next_cursor=next_cursor)

    def get_access(
        self, requirement_id: str, user_id: str, *, lock: bool = False
    ) -> RequirementAccess | None:
        statement = (
            select(RequirementModel, ProjectModel, MembershipModel.role)
            .join(ProjectModel, ProjectModel.id == RequirementModel.project_id)
            .join(WorkspaceModel, WorkspaceModel.id == ProjectModel.workspace_id)
            .join(MembershipModel, MembershipModel.workspace_id == WorkspaceModel.id)
            .where(
                RequirementModel.id == requirement_id,
                ProjectModel.deleted_at.is_(None),
                MembershipModel.user_id == user_id,
            )
        )
        if lock:
            statement = statement.with_for_update()
        row = self._session.execute(statement).first()
        if row is None:
            return None
        requirement_model, project_model, role = row
        version_model = self._session.get(
            RequirementVersionModel, requirement_model.current_version_id
        )
        if version_model is None:
            raise RuntimeError("Current requirement version is missing")
        email = self._session.scalar(
            select(UserModel.email_normalized).where(
                UserModel.id == version_model.created_by
            )
        )
        if email is None:
            raise RuntimeError("Version author is missing")
        return RequirementAccess(
            project=Project(
                id=project_model.id,
                workspace_id=project_model.workspace_id,
                name=project_model.name,
                context=project_model.context,
                revision=project_model.revision,
                created_by=project_model.created_by,
                created_at=project_model.created_at,
            ),
            requirement=Requirement(
                id=requirement_model.id,
                project_id=requirement_model.project_id,
                state=RequirementState.DRAFT,
                revision=requirement_model.revision,
                current_version=self._to_version(version_model, email),
                created_by=requirement_model.created_by,
                created_at=requirement_model.created_at,
            ),
            role=WorkspaceRole(role),
        )

    def update(
        self,
        requirement_id: str,
        title: str,
        story: str,
        context: str,
        actor_id: str,
        base_version_id: str,
        revision: int,
    ) -> Requirement:
        requirement = self._session.scalar(
            select(RequirementModel)
            .where(RequirementModel.id == requirement_id)
            .with_for_update()
        )
        if (
            requirement is None
            or requirement.revision != revision
            or requirement.current_version_id != base_version_id
        ):
            raise VersionConflict
        current = self._session.get(RequirementVersionModel, requirement.current_version_id)
        if current is None:
            raise RuntimeError("Current requirement version is missing")
        if (
            current.title != title
            or current.story != story
            or current.context_snapshot != context
        ):
            now = datetime.now(UTC)
            version = RequirementVersionModel(
                id=str(uuid4()),
                requirement_id=requirement.id,
                number=requirement.revision + 1,
                title=title,
                story=story,
                context_snapshot=context,
                content_hash=self._content_hash(title, story, context),
                created_by=actor_id,
                created_at=now,
            )
            self._session.add(version)
            requirement.current_version_id = version.id
            requirement.revision += 1
            self._session.flush()
            current = version
        email = self._session.scalar(
            select(UserModel.email_normalized).where(UserModel.id == current.created_by)
        )
        if email is None:
            raise RuntimeError("Version author is missing")
        return Requirement(
            id=requirement.id,
            project_id=requirement.project_id,
            state=RequirementState.DRAFT,
            revision=requirement.revision,
            current_version=self._to_version(current, email),
            created_by=requirement.created_by,
            created_at=requirement.created_at,
        )

    def list_versions(
        self, requirement_id: str, limit: int, cursor: CursorPosition | None
    ) -> Page[RequirementVersion]:
        statement = (
            select(RequirementVersionModel, UserModel.email_normalized)
            .join(UserModel, UserModel.id == RequirementVersionModel.created_by)
            .where(RequirementVersionModel.requirement_id == requirement_id)
            .order_by(RequirementVersionModel.created_at, RequirementVersionModel.id)
        )
        if cursor is not None:
            statement = statement.where(
                or_(
                    RequirementVersionModel.created_at > cursor.created_at,
                    and_(
                        RequirementVersionModel.created_at == cursor.created_at,
                        RequirementVersionModel.id > cursor.id,
                    ),
                )
            )
        rows = self._session.execute(statement.limit(limit + 1)).all()
        has_more = len(rows) > limit
        selected = rows[:limit]
        items = [self._to_version(model, email) for model, email in selected]
        next_cursor = (
            CursorPosition(created_at=selected[-1][0].created_at, id=selected[-1][0].id)
            if has_more and selected
            else None
        )
        return Page(items=items, next_cursor=next_cursor)

    @staticmethod
    def _content_hash(title: str, story: str, context: str) -> str:
        content = json.dumps(
            {"context_snapshot": context, "story": story, "title": title},
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(content.encode("utf-8")).hexdigest()

    @staticmethod
    def _to_version(model: RequirementVersionModel, email: str) -> RequirementVersion:
        return RequirementVersion(
            id=model.id,
            requirement_id=model.requirement_id,
            number=model.number,
            title=model.title,
            story=model.story,
            context_snapshot=model.context_snapshot,
            content_hash=model.content_hash,
            created_by=model.created_by,
            author_email=email,
            created_at=model.created_at,
        )

