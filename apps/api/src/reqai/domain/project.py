from dataclasses import dataclass
from datetime import datetime

from reqai.domain.workspace import WorkspaceRole


@dataclass(frozen=True, slots=True)
class Project:
    id: str
    workspace_id: str
    name: str
    context: str
    revision: int
    created_by: str
    created_at: datetime


@dataclass(frozen=True, slots=True)
class ProjectSummary:
    id: str
    workspace_id: str
    name: str
    revision: int
    created_by: str
    created_at: datetime


@dataclass(frozen=True, slots=True)
class ProjectAccess:
    project: Project
    role: WorkspaceRole

