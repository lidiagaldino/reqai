from reqai.application.errors.workspaces import (
    MemberUnavailable,
    WorkspaceForbidden,
    WorkspaceNotFound,
)
from reqai.application.ports.workspace_repository import WorkspaceRepository
from reqai.domain.workspace import (
    CursorPosition,
    Page,
    Workspace,
    WorkspaceMember,
    WorkspaceRole,
    WorkspaceSummary,
)


class CreateWorkspace:
    def __init__(self, workspaces: WorkspaceRepository) -> None:
        self._workspaces = workspaces

    def execute(self, name: str, creator_id: str) -> Workspace:
        return self._workspaces.create_with_owner(name, creator_id)


class ListWorkspaces:
    def __init__(self, workspaces: WorkspaceRepository) -> None:
        self._workspaces = workspaces

    def execute(
        self, user_id: str, limit: int, cursor: CursorPosition | None
    ) -> Page[WorkspaceSummary]:
        return self._workspaces.list_for_user(user_id, limit, cursor)


class RenameWorkspace:
    def __init__(self, workspaces: WorkspaceRepository) -> None:
        self._workspaces = workspaces

    def execute(self, workspace_id: str, actor_id: str, name: str) -> Workspace:
        access = self._workspaces.get_access(workspace_id, actor_id, lock=True)
        if access is None:
            raise WorkspaceNotFound
        if access.role is not WorkspaceRole.OWNER:
            raise WorkspaceForbidden
        return self._workspaces.rename(workspace_id, name)


class ListWorkspaceMembers:
    def __init__(self, workspaces: WorkspaceRepository) -> None:
        self._workspaces = workspaces

    def execute(
        self,
        workspace_id: str,
        actor_id: str,
        limit: int,
        cursor: CursorPosition | None,
    ) -> Page[WorkspaceMember]:
        if self._workspaces.get_access(workspace_id, actor_id) is None:
            raise WorkspaceNotFound
        return self._workspaces.list_members(workspace_id, limit, cursor)


class AddWorkspaceMember:
    def __init__(self, workspaces: WorkspaceRepository) -> None:
        self._workspaces = workspaces

    def execute(self, workspace_id: str, actor_id: str, email: str) -> WorkspaceMember:
        access = self._workspaces.get_access(workspace_id, actor_id, lock=True)
        if access is None:
            raise WorkspaceNotFound
        if access.role is not WorkspaceRole.OWNER:
            raise WorkspaceForbidden

        user_id = self._workspaces.find_user_id_by_email(email)
        if user_id is None:
            raise MemberUnavailable
        return self._workspaces.add_member(workspace_id, user_id)


class RemoveWorkspaceMember:
    def __init__(self, workspaces: WorkspaceRepository) -> None:
        self._workspaces = workspaces

    def execute(self, workspace_id: str, actor_id: str, user_id: str) -> None:
        access = self._workspaces.get_access(workspace_id, actor_id, lock=True)
        if access is None:
            raise WorkspaceNotFound
        if access.role is not WorkspaceRole.OWNER:
            raise WorkspaceForbidden
        self._workspaces.remove_member(workspace_id, user_id)
