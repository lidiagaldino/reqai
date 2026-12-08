from typing import Protocol

from reqai.domain.requirement import (
    Requirement,
    RequirementAccess,
    RequirementState,
    RequirementSummary,
    RequirementVersion,
)
from reqai.domain.workspace import CursorPosition, Page


class RequirementRepository(Protocol):
    def create(
        self, project_id: str, creator_id: str, title: str, story: str, context: str
    ) -> Requirement: ...

    def list_for_project(
        self,
        project_id: str,
        query: str | None,
        state: RequirementState | None,
        limit: int,
        cursor: CursorPosition | None,
    ) -> Page[RequirementSummary]: ...

    def get_access(
        self, requirement_id: str, user_id: str, *, lock: bool = False
    ) -> RequirementAccess | None: ...

    def update(
        self,
        requirement_id: str,
        title: str,
        story: str,
        context: str,
        actor_id: str,
        base_version_id: str,
        revision: int,
    ) -> Requirement: ...

    def list_versions(
        self, requirement_id: str, limit: int, cursor: CursorPosition | None
    ) -> Page[RequirementVersion]: ...

