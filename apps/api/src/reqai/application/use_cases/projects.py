from reqai.application.errors.projects import ProjectNotFound
from reqai.application.errors.workspaces import WorkspaceForbidden
from reqai.application.ports.project_repository import ProjectRepository
from reqai.application.ports.workspace_repository import WorkspaceRepository
from reqai.domain.project import Project, ProjectSummary
from reqai.domain.workspace import CursorPosition, Page, WorkspaceRole


class CreateProject:
    def __init__(self, projects: ProjectRepository, workspaces: WorkspaceRepository) -> None:
        self._projects = projects
        self._workspaces = workspaces

    def execute(
        self, workspace_id: str, actor_id: str, name: str, context: str
    ) -> Project:
        if self._workspaces.get_access(workspace_id, actor_id, lock=True) is None:
            raise ProjectNotFound
        return self._projects.create(workspace_id, name, context, actor_id)


class ListProjects:
    def __init__(self, projects: ProjectRepository, workspaces: WorkspaceRepository) -> None:
        self._projects = projects
        self._workspaces = workspaces

    def execute(
        self,
        workspace_id: str,
        actor_id: str,
        limit: int,
        cursor: CursorPosition | None,
    ) -> Page[ProjectSummary]:
        if self._workspaces.get_access(workspace_id, actor_id) is None:
            raise ProjectNotFound
        return self._projects.list_for_workspace(workspace_id, limit, cursor)


class GetProject:
    def __init__(self, projects: ProjectRepository) -> None:
        self._projects = projects

    def execute(self, project_id: str, actor_id: str) -> Project:
        access = self._projects.get_access(project_id, actor_id)
        if access is None:
            raise ProjectNotFound
        return access.project


class UpdateProject:
    def __init__(self, projects: ProjectRepository) -> None:
        self._projects = projects

    def execute(
        self, project_id: str, actor_id: str, name: str, context: str, revision: int
    ) -> Project:
        if self._projects.get_access(project_id, actor_id, lock=True) is None:
            raise ProjectNotFound
        return self._projects.update(project_id, name, context, revision)


class DeleteProject:
    def __init__(self, projects: ProjectRepository) -> None:
        self._projects = projects

    def execute(self, project_id: str, actor_id: str) -> None:
        access = self._projects.get_access(project_id, actor_id, lock=True)
        if access is None:
            raise ProjectNotFound
        if access.role is not WorkspaceRole.OWNER:
            raise WorkspaceForbidden
        self._projects.delete(project_id)

