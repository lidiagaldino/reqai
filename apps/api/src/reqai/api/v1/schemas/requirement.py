from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from reqai.domain.requirement import RequirementState


def _normalize_required_text(value: str, label: str) -> str:
    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{label} must not be blank.")
    return normalized


class RequirementCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=150)
    story: str = Field(min_length=1, max_length=10_000)

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        return _normalize_required_text(value, "Title")

    @field_validator("story")
    @classmethod
    def normalize_story(cls, value: str) -> str:
        return _normalize_required_text(value, "Story")


class RequirementUpdateRequest(RequirementCreateRequest):
    base_version_id: UUID
    revision: int = Field(ge=1)


class RequirementVersionResponse(BaseModel):
    id: UUID
    requirement_id: UUID
    number: int
    title: str
    story: str
    context_snapshot: str
    content_hash: str
    created_by: str
    author_email: str
    created_at: datetime


class RequirementResponse(BaseModel):
    id: UUID
    project_id: UUID
    state: RequirementState
    revision: int
    current_version: RequirementVersionResponse
    created_by: str
    created_at: datetime


class RequirementSummaryResponse(BaseModel):
    id: UUID
    project_id: UUID
    state: RequirementState
    revision: int
    version_id: UUID
    title: str
    story: str
    created_at: datetime


class RequirementListResponse(BaseModel):
    items: list[RequirementSummaryResponse]
    next_cursor: str | None


class RequirementVersionListResponse(BaseModel):
    items: list[RequirementVersionResponse]
    next_cursor: str | None

