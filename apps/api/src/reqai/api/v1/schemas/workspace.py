import re
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from reqai.domain.workspace import WorkspaceRole


class WorkspaceCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=150)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Workspace name must not be blank.")
        return normalized


class WorkspaceUpdateRequest(WorkspaceCreateRequest):
    pass


class WorkspaceMemberCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=3, max_length=320)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        normalized = value.strip().casefold()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", normalized):
            raise ValueError("A valid email address is required.")
        return normalized


class WorkspaceResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    name: str
    role: WorkspaceRole
    created_at: datetime


class WorkspaceListResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[WorkspaceResponse]
    next_cursor: str | None


class WorkspaceMemberResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: str
    email: str
    role: WorkspaceRole
    created_at: datetime


class WorkspaceMemberListResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[WorkspaceMemberResponse]
    next_cursor: str | None
