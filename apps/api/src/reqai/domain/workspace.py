from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class WorkspaceRole(StrEnum):
    OWNER = "OWNER"
    MEMBER = "MEMBER"


@dataclass(frozen=True, slots=True)
class Workspace:
    id: str
    name: str
    created_by: str
    created_at: datetime


@dataclass(frozen=True, slots=True)
class WorkspaceAccess:
    workspace: Workspace
    role: WorkspaceRole


@dataclass(frozen=True, slots=True)
class WorkspaceSummary:
    id: str
    name: str
    role: WorkspaceRole
    created_at: datetime


@dataclass(frozen=True, slots=True)
class WorkspaceMember:
    user_id: str
    email: str
    role: WorkspaceRole
    created_at: datetime


@dataclass(frozen=True, slots=True)
class CursorPosition:
    created_at: datetime
    id: str


@dataclass(frozen=True, slots=True)
class Page[Item]:
    items: list[Item]
    next_cursor: CursorPosition | None
