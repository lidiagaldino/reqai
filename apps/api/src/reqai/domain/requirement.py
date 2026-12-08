from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from reqai.domain.project import Project
from reqai.domain.workspace import WorkspaceRole


class RequirementState(StrEnum):
    DRAFT = "DRAFT"


@dataclass(frozen=True, slots=True)
class RequirementVersion:
    id: str
    requirement_id: str
    number: int
    title: str
    story: str
    context_snapshot: str
    content_hash: str
    created_by: str
    author_email: str
    created_at: datetime


@dataclass(frozen=True, slots=True)
class Requirement:
    id: str
    project_id: str
    state: RequirementState
    revision: int
    current_version: RequirementVersion
    created_by: str
    created_at: datetime


@dataclass(frozen=True, slots=True)
class RequirementSummary:
    id: str
    project_id: str
    state: RequirementState
    revision: int
    version_id: str
    title: str
    story: str
    created_at: datetime


@dataclass(frozen=True, slots=True)
class RequirementAccess:
    project: Project
    requirement: Requirement
    role: WorkspaceRole

