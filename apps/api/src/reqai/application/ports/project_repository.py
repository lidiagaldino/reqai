from typing import Protocol

from reqai.domain.project import Project, ProjectAccess, ProjectSummary
from reqai.domain.workspace import CursorPosition, Page


class ProjectRepository(Protocol):
    def create(
        self, workspace_id: str, name: str, context: str, creator_id: str
    ) -> Project: ...

    def list_for_workspace(
        self, workspace_id: str, limit: int, cursor: CursorPosition | None
    ) -> Page[ProjectSummary]: ...

    def get_access(
        self, project_id: str, user_id: str, *, lock: bool = False
    ) -> ProjectAccess | None: ...

    def update(
        self, project_id: str, name: str, context: str, revision: int
    ) -> Project: ...

    def delete(self, project_id: str) -> None: ...

