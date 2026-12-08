from reqai.application.errors.projects import ProjectNotFound, RequirementNotFound
from reqai.application.ports.project_repository import ProjectRepository
from reqai.application.ports.requirement_repository import RequirementRepository
from reqai.domain.requirement import (
    Requirement,
    RequirementState,
    RequirementSummary,
    RequirementVersion,
)
from reqai.domain.workspace import CursorPosition, Page


class CreateRequirement:
    def __init__(self, requirements: RequirementRepository, projects: ProjectRepository) -> None:
        self._requirements = requirements
        self._projects = projects

    def execute(self, project_id: str, actor_id: str, title: str, story: str) -> Requirement:
        access = self._projects.get_access(project_id, actor_id, lock=True)
        if access is None:
            raise ProjectNotFound
        return self._requirements.create(
            project_id, actor_id, title, story, access.project.context
        )


class ListRequirements:
    def __init__(self, requirements: RequirementRepository, projects: ProjectRepository) -> None:
        self._requirements = requirements
        self._projects = projects

    def execute(
        self,
        project_id: str,
        actor_id: str,
        query: str | None,
        state: RequirementState | None,
        limit: int,
        cursor: CursorPosition | None,
    ) -> Page[RequirementSummary]:
        if self._projects.get_access(project_id, actor_id) is None:
            raise ProjectNotFound
        return self._requirements.list_for_project(project_id, query, state, limit, cursor)


class GetRequirement:
    def __init__(self, requirements: RequirementRepository) -> None:
        self._requirements = requirements

    def execute(self, requirement_id: str, actor_id: str) -> Requirement:
        access = self._requirements.get_access(requirement_id, actor_id)
        if access is None:
            raise RequirementNotFound
        return access.requirement


class UpdateRequirement:
    def __init__(self, requirements: RequirementRepository) -> None:
        self._requirements = requirements

    def execute(
        self,
        requirement_id: str,
        actor_id: str,
        title: str,
        story: str,
        base_version_id: str,
        revision: int,
    ) -> Requirement:
        access = self._requirements.get_access(requirement_id, actor_id, lock=True)
        if access is None:
            raise RequirementNotFound
        return self._requirements.update(
            requirement_id,
            title,
            story,
            access.project.context,
            actor_id,
            base_version_id,
            revision,
        )


class ListRequirementVersions:
    def __init__(self, requirements: RequirementRepository) -> None:
        self._requirements = requirements

    def execute(
        self,
        requirement_id: str,
        actor_id: str,
        limit: int,
        cursor: CursorPosition | None,
    ) -> Page[RequirementVersion]:
        if self._requirements.get_access(requirement_id, actor_id) is None:
            raise RequirementNotFound
        return self._requirements.list_versions(requirement_id, limit, cursor)

