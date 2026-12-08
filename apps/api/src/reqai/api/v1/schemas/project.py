from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProjectCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=150)
    context: str = Field(default="", max_length=20_000)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Project name must not be blank.")
        return normalized


class ProjectUpdateRequest(ProjectCreateRequest):
    revision: int = Field(ge=1)


class ProjectResponse(BaseModel):
    id: UUID
    workspace_id: UUID
    name: str
    context: str
    revision: int
    created_by: str
    created_at: datetime


class ProjectSummaryResponse(BaseModel):
    id: UUID
    workspace_id: UUID
    name: str
    revision: int
    created_by: str
    created_at: datetime


class ProjectListResponse(BaseModel):
    items: list[ProjectSummaryResponse]
    next_cursor: str | None

