from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Strategy = Literal["ZERO_SHOT", "FEW_SHOT"]
RunStatus = Literal["started", "completed", "failed"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class PromptFingerprint(StrictModel):
    strategy: Strategy
    version: str = Field(min_length=1)
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


class ExperimentManifest(StrictModel):
    experiment_id: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")
    created_at: datetime
    runner_version: str
    dataset_id: str
    dataset_version: str
    dataset_status: str
    dataset_sha256: dict[str, str]
    evaluation_sample_ids: list[str]
    dev_sample_ids: list[str]
    provider: Literal["fake", "gemini"]
    model_requested: str
    generation_config: dict[str, int | float]
    min_request_interval_seconds: float = Field(default=0, ge=0)
    schema_version: str
    schema_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    prompts: list[PromptFingerprint] = Field(min_length=2, max_length=2)
    python_version: str
    planned_calls: int = Field(ge=0)
    is_fake: bool

    @model_validator(mode="after")
    def validate_experiment_configuration(self) -> ExperimentManifest:
        if self.is_fake != (self.provider == "fake"):
            raise ValueError("is_fake must match the selected provider")
        if {prompt.strategy for prompt in self.prompts} != {"ZERO_SHOT", "FEW_SHOT"}:
            raise ValueError("manifest must fingerprint both prompt strategies")
        if len(self.evaluation_sample_ids) != 6 or len(self.dev_sample_ids) != 2:
            raise ValueError("B08 manifests require the B02 6 evaluation and 2 dev samples")
        return self


class ExecutionRecord(StrictModel):
    experiment_id: str
    attempt_id: str
    sample_id: str
    category: Literal["simple", "complex", "problematic"]
    strategy: Strategy
    attempt: int = Field(ge=1)
    status: RunStatus
    provider: str
    model_requested: str
    model_id: str
    prompt_version: str
    prompt_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    schema_version: str
    schema_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    generation_config: dict[str, int | float]
    started_at: datetime
    finished_at: datetime | None = None
    latency_ms: int | None = Field(default=None, ge=0)
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    total_tokens: int | None = Field(default=None, ge=0)
    output: dict[str, Any] | None = None
    error_code: str | None = None
    is_fake: bool

    @model_validator(mode="after")
    def validate_attempt_state(self) -> ExecutionRecord:
        if self.status == "started":
            if any(
                value is not None
                for value in (
                    self.finished_at,
                    self.latency_ms,
                    self.input_tokens,
                    self.output_tokens,
                    self.total_tokens,
                    self.output,
                    self.error_code,
                )
            ):
                raise ValueError("started events cannot contain a final result")
        elif self.finished_at is None:
            raise ValueError("completed or failed events require finished_at")
        elif self.status == "completed" and (self.output is None or self.error_code is not None):
            raise ValueError("completed events require structured output and no failure code")
        elif self.status == "failed" and (self.error_code is None or self.output is not None):
            raise ValueError("failed events require a sanitized error code and no output")
        return self

