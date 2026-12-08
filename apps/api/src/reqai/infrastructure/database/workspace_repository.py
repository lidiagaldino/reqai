from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from reqai.application.errors.workspaces import (
    DuplicateMembership,
    LastOwnerRequired,
    MemberNotFound,
)
from reqai.domain.workspace import (
    CursorPosition,
    Page,
    Workspace,
    WorkspaceAccess,
    WorkspaceMember,
    WorkspaceRole,
    WorkspaceSummary,
)
from reqai.infrastructure.database.models import MembershipModel, UserModel, WorkspaceModel


class SqlAlchemyWorkspaceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create_with_owner(self, name: str, creator_id: str) -> Workspace:
        model = WorkspaceModel(
            id=str(uuid4()),
            name=name,
            created_by=creator_id,
            created_at=datetime.now(UTC),
        )
        self._session.add(model)
        self._session.flush()
        self._session.add(
            MembershipModel(
                workspace_id=model.id,
                user_id=creator_id,
                role=WorkspaceRole.OWNER.value,
                created_at=datetime.now(UTC),
            )
        )
        self._session.flush()
        return self._to_workspace(model)

    def list_for_user(
        self, user_id: str, limit: int, cursor: CursorPosition | None
    ) -> Page[WorkspaceSummary]:
        statement = (
            select(WorkspaceModel, MembershipModel.role)
            .join(MembershipModel, MembershipModel.workspace_id == WorkspaceModel.id)
            .where(MembershipModel.user_id == user_id)
            .order_by(WorkspaceModel.created_at, WorkspaceModel.id)
        )
        if cursor is not None:
            statement = statement.where(
                or_(
                    WorkspaceModel.created_at > cursor.created_at,
                    and_(
                        WorkspaceModel.created_at == cursor.created_at,
                        WorkspaceModel.id > cursor.id,
                    ),
                )
            )
        rows = self._session.execute(statement.limit(limit + 1)).all()
        summaries = [
            WorkspaceSummary(
                id=workspace.id,
                name=workspace.name,
                role=WorkspaceRole(role),
                created_at=workspace.created_at,
            )
            for workspace, role in rows
        ]
        has_more = len(summaries) > limit
        items = summaries[:limit]
        next_cursor = (
            CursorPosition(created_at=items[-1].created_at, id=items[-1].id)
            if has_more and items
            else None
        )
        return Page(items=items, next_cursor=next_cursor)

    def get_access(
        self, workspace_id: str, user_id: str, *, lock: bool = False
    ) -> WorkspaceAccess | None:
        statement = select(WorkspaceModel).where(WorkspaceModel.id == workspace_id)
        if lock:
            statement = statement.with_for_update()
        workspace = self._session.scalar(statement)
        if workspace is None:
            return None
        role = self._session.scalar(
            select(MembershipModel.role).where(
                MembershipModel.workspace_id == workspace_id,
                MembershipModel.user_id == user_id,
            )
        )
        if role is None:
            return None
        return WorkspaceAccess(workspace=self._to_workspace(workspace), role=WorkspaceRole(role))

    def rename(self, workspace_id: str, name: str) -> Workspace:
        model = self._session.get(WorkspaceModel, workspace_id)
        if model is None:
            # The workspace row was locked by get_access inside this transaction.
            raise RuntimeError("Workspace disappeared during rename")
        model.name = name
        self._session.flush()
        return self._to_workspace(model)

    def list_members(
        self, workspace_id: str, limit: int, cursor: CursorPosition | None
    ) -> Page[WorkspaceMember]:
        statement = (
            select(MembershipModel, UserModel.email_normalized)
            .join(UserModel, UserModel.id == MembershipModel.user_id)
            .where(MembershipModel.workspace_id == workspace_id)
            .order_by(MembershipModel.created_at, MembershipModel.user_id)
        )
        if cursor is not None:
            statement = statement.where(
                or_(
                    MembershipModel.created_at > cursor.created_at,
                    and_(
                        MembershipModel.created_at == cursor.created_at,
                        MembershipModel.user_id > cursor.id,
                    ),
                )
            )
        rows = self._session.execute(statement.limit(limit + 1)).all()
        members = [
            WorkspaceMember(
                user_id=membership.user_id,
                email=email,
                role=WorkspaceRole(membership.role),
                created_at=membership.created_at,
            )
            for membership, email in rows
        ]
        has_more = len(members) > limit
        items = members[:limit]
        next_cursor = (
            CursorPosition(created_at=items[-1].created_at, id=items[-1].user_id)
            if has_more and items
            else None
        )
        return Page(items=items, next_cursor=next_cursor)

    def find_user_id_by_email(self, email: str) -> str | None:
        return self._session.scalar(
            select(UserModel.id).where(UserModel.email_normalized == email)
        )

    def add_member(self, workspace_id: str, user_id: str) -> WorkspaceMember:
        existing = self._session.get(MembershipModel, (workspace_id, user_id))
        if existing is not None:
            raise DuplicateMembership
        email = self._session.scalar(
            select(UserModel.email_normalized).where(UserModel.id == user_id)
        )
        if email is None:
            raise RuntimeError("Member account disappeared before membership creation")
        created_at = datetime.now(UTC)
        membership = MembershipModel(
            workspace_id=workspace_id,
            user_id=user_id,
            role=WorkspaceRole.MEMBER.value,
            created_at=created_at,
        )
        self._session.add(membership)
        self._session.flush()
        return WorkspaceMember(
            user_id=user_id,
            email=email,
            role=WorkspaceRole.MEMBER,
            created_at=created_at,
        )

    def remove_member(self, workspace_id: str, user_id: str) -> None:
        membership = self._session.get(MembershipModel, (workspace_id, user_id))
        if membership is None:
            raise MemberNotFound
        if membership.role == WorkspaceRole.OWNER.value:
            owner_count = self._session.scalar(
                select(func.count())
                .select_from(MembershipModel)
                .where(
                    MembershipModel.workspace_id == workspace_id,
                    MembershipModel.role == WorkspaceRole.OWNER.value,
                )
            )
            if owner_count is None or owner_count <= 1:
                raise LastOwnerRequired
        self._session.delete(membership)
        self._session.flush()

    @staticmethod
    def _to_workspace(model: WorkspaceModel) -> Workspace:
        return Workspace(
            id=model.id,
            name=model.name,
            created_by=model.created_by,
            created_at=model.created_at,
        )
