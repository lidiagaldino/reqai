from typing import Protocol

from reqai.domain.workspace import (
    CursorPosition,
    Page,
    Workspace,
    WorkspaceAccess,
    WorkspaceMember,
    WorkspaceSummary,
)


class WorkspaceRepository(Protocol):
    def create_with_owner(self, name: str, creator_id: str) -> Workspace: ...

    def list_for_user(
        self, user_id: str, limit: int, cursor: CursorPosition | None
    ) -> Page[WorkspaceSummary]: ...

    def get_access(
        self, workspace_id: str, user_id: str, *, lock: bool = False
    ) -> WorkspaceAccess | None: ...

    def rename(self, workspace_id: str, name: str) -> Workspace: ...

    def list_members(
        self, workspace_id: str, limit: int, cursor: CursorPosition | None
    ) -> Page[WorkspaceMember]: ...

    def find_user_id_by_email(self, email: str) -> str | None: ...

    def add_member(self, workspace_id: str, user_id: str) -> WorkspaceMember: ...

    def remove_member(self, workspace_id: str, user_id: str) -> None: ...
