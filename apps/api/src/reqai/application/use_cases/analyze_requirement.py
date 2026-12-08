import hashlib
import json
import time

from pydantic import BaseModel, ValidationError

from reqai.application.ports.analysis_repository import (
    AnalysisRepository,
)
from reqai.application.ports.llm_provider import (
    LLMGenerationConfig,
    LLMInvalidResponseError,
    LLMMessage,
    LLMOutputEvidenceInvalidError,
    LLMOutputSchemaInvalidError,
    LLMProvider,
    LLMProviderError,
)
from reqai.domain.analysis import (
    AnalysisEvidenceSource,
    AnalysisResult,
    CriterionOrigin,
)
from reqai.infrastructure.llm.analysis_prompt import (
    PROMPT_HASH,
    PROMPT_VERSION,
    SCHEMA_VERSION,
    STRATEGY,
    analysis_system_prompt,
)


class AnalysisValidationError(Exception):
    pass


def validate_analysis_evidence(result: AnalysisResult, snapshot: dict[str, str]) -> None:
    for item in result.quality:
        for evidence in item.evidence:
            _validate_quote(evidence.source, evidence.quote, snapshot)
    for item in result.issues:
        for evidence in item.evidence:
            _validate_quote(evidence.source, evidence.quote, snapshot)
    for item in result.criteria:
        for evidence in item.evidence:
            _validate_quote(evidence.source, evidence.quote, snapshot)
        if item.origin == CriterionOrigin.EXPLICIT and not item.evidence:
            raise AnalysisValidationError("Explicit criteria require literal evidence.")


def _validate_quote(
    source: AnalysisEvidenceSource, quote: str, snapshot: dict[str, str]
) -> None:
    if quote not in snapshot[source.value]:
        raise AnalysisValidationError("Evidence is not a literal excerpt from the version.")


class AnalyzeRequirement:
    def __init__(
        self,
        repository: AnalysisRepository,
        provider: LLMProvider,
        generation_config: LLMGenerationConfig,
        max_calls_per_day: int,
    ) -> None:
        self._repository = repository
        self._provider = provider
        self._generation_config = generation_config
        self._max_calls_per_day = max_calls_per_day

    async def execute(
        self,
        requirement_id: str,
        version_id: str,
        user_id: str,
        idempotency_key: str,
    ):
        snapshot = self._repository.get_snapshot(requirement_id, version_id, user_id)
        requested_model = getattr(self._provider, "model", None)
        requested_model = requested_model or getattr(self._provider, "model_id", "unknown")
        provider_name = getattr(self._provider, "provider_name", "unknown")
        schema_hash = hashlib.sha256(
            json.dumps(AnalysisResult.model_json_schema(), sort_keys=True).encode()
        ).hexdigest()
        prepared = self._repository.prepare(
            snapshot,
            user_id,
            idempotency_key,
            self._max_calls_per_day,
            provider_name,
            requested_model,
            PROMPT_VERSION,
            PROMPT_HASH,
            SCHEMA_VERSION,
            schema_hash,
            STRATEGY,
            bool(getattr(self._provider, "is_fake", False)),
        )
        if not prepared.should_execute:
            return prepared.analysis, True

        started = time.monotonic()
        input_snapshot = {
            "snapshot_id": snapshot.version_id,
            "title": snapshot.title,
            "story": snapshot.story,
            "context": snapshot.context,
            "confirmed_rules": [],
            "confirmed_answers": [],
            "locale": "pt-BR",
            "schema_version": SCHEMA_VERSION,
        }
        messages = [
            LLMMessage(role="system", content=analysis_system_prompt()),
            LLMMessage(
                role="user",
                content=json.dumps(input_snapshot, ensure_ascii=False, separators=(",", ":")),
            ),
        ]
        try:
            response = await self._provider.generate(
                messages, AnalysisResult, self._generation_config
            )
            if not isinstance(response.output, AnalysisResult):
                if isinstance(response.output, BaseModel):
                    try:
                        result = AnalysisResult.model_validate(response.output.model_dump())
                    except ValidationError:
                        raise LLMOutputSchemaInvalidError from None
                else:
                    raise LLMInvalidResponseError
            else:
                result = response.output
            validate_analysis_evidence(result, input_snapshot)
            latency_ms = max(0, round((time.monotonic() - started) * 1000))
            self._repository.complete(
                prepared.analysis.id,
                result.model_dump(mode="json"),
                response.input_tokens,
                response.output_tokens,
                latency_ms,
                response.provider,
                response.model_id,
            )
        except LLMProviderError as error:
            self._repository.fail(
                prepared.analysis.id,
                error.code,
                error.public_message,
                max(0, round((time.monotonic() - started) * 1000)),
            )
        except AnalysisValidationError:
            error = LLMOutputEvidenceInvalidError()
            self._repository.fail(
                prepared.analysis.id,
                error.code,
                error.public_message,
                max(0, round((time.monotonic() - started) * 1000)),
            )
        except ValidationError:
            error = LLMOutputSchemaInvalidError()
            self._repository.fail(
                prepared.analysis.id,
                error.code,
                error.public_message,
                max(0, round((time.monotonic() - started) * 1000)),
            )
        except (ValueError, TypeError):
            self._repository.fail(
                prepared.analysis.id,
                "LLM_INVALID_RESPONSE",
                "The analysis provider returned an invalid structured result.",
                max(0, round((time.monotonic() - started) * 1000)),
            )
        except Exception:
            self._repository.fail(
                prepared.analysis.id,
                "LLM_UNAVAILABLE",
                "The analysis provider could not complete the request.",
                max(0, round((time.monotonic() - started) * 1000)),
            )
        return self._repository.get(prepared.analysis.id, user_id), False

