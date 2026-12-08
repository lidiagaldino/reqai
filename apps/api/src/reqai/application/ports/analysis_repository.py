from typing import Protocol

from reqai.domain.analysis import (
    AnalysisExecution,
    AnalysisSnapshot,
    PreparedAnalysis,
)
from reqai.domain.workspace import CursorPosition, Page


class AnalysisNotFound(Exception):
    pass


class AnalysisQuotaExceeded(Exception):
    pass


class AnalysisIdempotencyConflict(Exception):
    pass


class AnalysisRepository(Protocol):
    def get_snapshot(
        self, requirement_id: str, version_id: str, user_id: str
    ) -> AnalysisSnapshot: ...

    def prepare(
        self,
        snapshot: AnalysisSnapshot,
        user_id: str,
        idempotency_key: str,
        max_calls_per_day: int,
        provider: str,
        model_id: str,
        prompt_version: str,
        prompt_hash: str,
        schema_version: str,
        schema_hash: str,
        strategy: str,
        is_fake: bool,
    ) -> PreparedAnalysis: ...

    def complete(
        self,
        analysis_id: str,
        result: dict[str, object],
        tokens_in: int | None,
        tokens_out: int | None,
        latency_ms: int,
        provider: str,
        model_id: str,
    ) -> None: ...

    def fail(
        self,
        analysis_id: str,
        error_code: str,
        error_message: str,
        latency_ms: int,
    ) -> None: ...

    def get(self, analysis_id: str, user_id: str) -> AnalysisExecution: ...

    def list_for_requirement(
        self,
        requirement_id: str,
        user_id: str,
        version_id: str | None,
        limit: int,
        cursor: CursorPosition | None,
    ) -> Page[AnalysisExecution]: ...
