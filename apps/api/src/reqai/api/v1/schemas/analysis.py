from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from reqai.domain.analysis import AnalysisResult, AnalysisStatus


class AnalysisCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version_id: UUID


class AnalysisErrorResponse(BaseModel):
    code: str
    message: str


class AnalysisResponse(BaseModel):
    id: UUID
    requirement_id: UUID
    version_id: UUID
    status: AnalysisStatus
    result: AnalysisResult | None
    error: AnalysisErrorResponse | None
    provider: str
    model_id: str
    prompt_version: str
    schema_version: str
    strategy: str
    tokens_in: int | None
    tokens_out: int | None
    latency_ms: int | None
    started_at: datetime
    finished_at: datetime | None
    is_fake: bool


class AnalysisListResponse(BaseModel):
    items: list[AnalysisResponse] = Field(max_length=100)
    next_cursor: str | None
