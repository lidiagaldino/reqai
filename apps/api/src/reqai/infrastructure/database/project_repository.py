from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from reqai.application.errors.projects import ProjectConflict
from reqai.domain.project import Project, ProjectAccess, ProjectSummary
from reqai.domain.workspace import CursorPosition, Page, WorkspaceRole
from reqai.infrastructure.database.models import MembershipModel, ProjectModel, WorkspaceModel


class SqlAlchemyProjectRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(
        self, workspace_id: str, name: str, context: str, creator_id: str
    ) -> Project:
        model = ProjectModel(
            id=str(uuid4()),
            workspace_id=workspace_id,
            name=name,
            context=context,
            revision=1,
            created_by=creator_id,
            created_at=datetime.now(UTC),
        )
        self._session.add(model)
        self._session.flush()
        return self._to_project(model)

    def list_for_workspace(
        self, workspace_id: str, limit: int, cursor: CursorPosition | None
    ) -> Page[ProjectSummary]:
        statement = (
            select(ProjectModel)
            .where(
                ProjectModel.workspace_id == workspace_id,
                ProjectModel.deleted_at.is_(None),
            )
            .order_by(ProjectModel.created_at, ProjectModel.id)
        )
        if cursor is not None:
            statement = statement.where(
                or_(
                    ProjectModel.created_at > cursor.created_at,
                    and_(
                        ProjectModel.created_at == cursor.created_at,
                        ProjectModel.id > cursor.id,
                    ),
                )
            )
        rows = self._session.scalars(statement.limit(limit + 1)).all()
        has_more = len(rows) > limit
        selected = rows[:limit]
        items = [
            ProjectSummary(
                id=model.id,
                workspace_id=model.workspace_id,
                name=model.name,
                revision=model.revision,
                created_by=model.created_by,
                created_at=model.created_at,
            )
            for model in selected
        ]
        next_cursor = (
            CursorPosition(created_at=selected[-1].created_at, id=selected[-1].id)
            if has_more and selected
            else None
        )
        return Page(items=items, next_cursor=next_cursor)

    def get_access(
        self, project_id: str, user_id: str, *, lock: bool = False
    ) -> ProjectAccess | None:
        statement = (
            select(ProjectModel, MembershipModel.role)
            .join(WorkspaceModel, WorkspaceModel.id == ProjectModel.workspace_id)
            .join(MembershipModel, MembershipModel.workspace_id == WorkspaceModel.id)
            .where(
                ProjectModel.id == project_id,
                ProjectModel.deleted_at.is_(None),
                MembershipModel.user_id == user_id,
            )
        )
        if lock:
            statement = statement.with_for_update()
        row = self._session.execute(statement).first()
        if row is None:
            return None
        model, role = row
        return ProjectAccess(project=self._to_project(model), role=WorkspaceRole(role))

    def update(self, project_id: str, name: str, context: str, revision: int) -> Project:
        model = self._session.scalar(
            select(ProjectModel)
            .where(ProjectModel.id == project_id, ProjectModel.deleted_at.is_(None))
            .with_for_update()
        )
        if model is None or model.revision != revision:
            raise ProjectConflict
        if model.name != name or model.context != context:
            model.name = name
            model.context = context
            model.revision += 1
            self._session.flush()
        return self._to_project(model)

    def delete(self, project_id: str) -> None:
        model = self._session.scalar(
            select(ProjectModel)
            .where(ProjectModel.id == project_id, ProjectModel.deleted_at.is_(None))
            .with_for_update()
        )
        if model is None:
            raise ProjectConflict
        model.deleted_at = datetime.now(UTC)
        self._session.flush()

    @staticmethod
    def _to_project(model: ProjectModel) -> Project:
        return Project(
            id=model.id,
            workspace_id=model.workspace_id,
            name=model.name,
            context=model.context,
            revision=model.revision,
            created_by=model.created_by,
            created_at=model.created_at,
        )

