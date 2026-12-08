import asyncio
import traceback
from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import BaseModel, Field

from reqai.application.ports.llm_provider import (
    LLMAccessDeniedError,
    LLMAuthenticationError,
    LLMGenerationConfig,
    LLMInvalidRequestError,
    LLMInvalidResponseError,
    LLMMessage,
    LLMModelUnavailableError,
    LLMOutputIncompleteError,
    LLMRateLimitError,
    LLMRequestRejectedError,
    LLMTimeoutError,
    LLMUnavailableError,
)
from reqai.domain.analysis import AnalysisResult as DomainAnalysisResult
from reqai.infrastructure.llm.analysis_prompt import (
    PROMPT_HASH,
    PROMPT_VERSION,
    analysis_system_prompt,
)
from reqai.infrastructure.llm.gemini_provider import GeminiProvider, _project_gemini_schema


class AnalysisResult(BaseModel):
    summary: str


class BoundedItem(BaseModel):
    identifier: str = Field(min_length=1, max_length=8, pattern=r"^[A-Z]+$")


class BoundedSchema(BaseModel):
    items: list[BoundedItem] = Field(min_length=1, max_length=50)
    optional_note: str = Field(default="ok", max_length=20)


class StubInteractions:
    def __init__(self, result: Any = None, error: Exception | None = None) -> None:
        self.result = result
        self.error = error
        self.kwargs: dict[str, Any] | None = None

    async def create(self, **kwargs: Any) -> Any:
        self.kwargs = kwargs
        if self.error is not None:
            raise self.error
        return self.result


def make_provider(interaction: Any = None, error: Exception | None = None) -> tuple[
    GeminiProvider, StubInteractions
]:
    interactions = StubInteractions(interaction, error)
    client = SimpleNamespace(interactions=interactions)
    return GeminiProvider(api_key="test-key", model="gemini-test", client=client), interactions


def messages() -> list[LLMMessage]:
    return [
        LLMMessage(role="system", content="Analyze only the supplied input."),
        LLMMessage(role="user", content='{"story":"synthetic"}'),
    ]


def test_generate_uses_async_structured_output_and_maps_usage() -> None:
    interaction = SimpleNamespace(
        status="completed",
        output_text='{"summary":"synthetic result"}',
        model="gemini-observed",
        usage=SimpleNamespace(total_input_tokens=31, total_output_tokens=12, total_tokens=43),
    )
    provider, client = make_provider(interaction)

    response = asyncio.run(
        provider.generate(messages(), AnalysisResult, LLMGenerationConfig(max_output_tokens=500))
    )

    assert isinstance(response.output, AnalysisResult)
    assert response.output.summary == "synthetic result"
    assert response.provider == "gemini"
    assert response.requested_model == "gemini-test"
    assert response.model_id == "gemini-observed"
    assert (response.input_tokens, response.output_tokens, response.total_tokens) == (31, 12, 43)
    assert client.kwargs is not None
    assert client.kwargs["model"] == "gemini-test"
    assert client.kwargs["system_instruction"] == "Analyze only the supplied input."
    assert client.kwargs["input"] == '{"story":"synthetic"}'
    assert client.kwargs["response_format"] == {
        "type": "text",
        "mime_type": "application/json",
        "schema": AnalysisResult.model_json_schema(),
    }
    assert client.kwargs["generation_config"] == {"max_output_tokens": 500}
    assert client.kwargs["store"] is False
    assert client.kwargs["automatic_continuation"] is False


def test_provider_schema_drops_local_constraints_but_preserves_structure() -> None:
    interaction = SimpleNamespace(
        status="completed",
        output_text='{"items":[{"identifier":"A"}]}',
    )
    provider, client = make_provider(interaction)

    asyncio.run(provider.generate(messages(), BoundedSchema, LLMGenerationConfig()))

    assert client.kwargs is not None
    projected = client.kwargs["response_format"]["schema"]
    forbidden = {"default", "maxItems", "maxLength", "minItems", "minLength", "pattern"}

    def collect_keys(value: Any) -> set[str]:
        if isinstance(value, dict):
            return set(value).union(*(collect_keys(child) for child in value.values()))
        if isinstance(value, list):
            return set().union(*(collect_keys(child) for child in value))
        return set()

    assert not (collect_keys(projected) & forbidden)
    assert projected["type"] == "object"
    assert projected["required"] == ["items"]
    assert "minItems" not in projected["properties"]["items"]
    assert "maxItems" not in projected["properties"]["items"]
    assert projected["properties"]["items"]["items"] == {"$ref": "#/$defs/BoundedItem"}
    assert projected["$defs"]["BoundedItem"]["required"] == ["identifier"]
    assert projected["$defs"]["BoundedItem"]["properties"]["identifier"]["type"] == "string"


def test_analysis_schema_projection_removes_all_array_bounds() -> None:
    projected = _project_gemini_schema(DomainAnalysisResult.model_json_schema())

    assert "minItems" not in projected["properties"]["quality"]
    assert "maxItems" not in projected["properties"]["quality"]
    assert "maxItems" not in projected["properties"]["issues"]
    assert "maxItems" not in projected["$defs"]["RequirementIssue"]["properties"]["evidence"]


def test_prompt_v2_describes_domain_invariants_not_expressed_by_schema() -> None:
    prompt = analysis_system_prompt()

    assert PROMPT_VERSION == "v2"
    for invariant in (
        "I1` a `I999",
        "C1` a `C999",
        "R1` a `R999",
        "Q1` a `Q999",
        "exatamente cinco itens",
        "sem repetição",
        "substring exata",
    ):
        assert invariant in prompt
    assert len(PROMPT_HASH) == 64


def test_local_pydantic_constraints_still_reject_output_after_schema_projection() -> None:
    class OneItemOnly(BaseModel):
        items: list[int] = Field(max_length=1)

    provider, _ = make_provider(
        SimpleNamespace(status="completed", output_text='{"items":[1,2]}')
    )

    with pytest.raises(LLMInvalidResponseError):
        asyncio.run(provider.generate(messages(), OneItemOnly, LLMGenerationConfig()))


def test_generate_leaves_missing_usage_as_none() -> None:
    interaction = SimpleNamespace(
        status="completed",
        output_text='{"summary":"synthetic result"}',
        model=None,
        usage=None,
    )
    provider, _ = make_provider(interaction)

    response = asyncio.run(provider.generate(messages(), AnalysisResult, LLMGenerationConfig()))

    assert (response.input_tokens, response.output_tokens, response.total_tokens) == (
        None,
        None,
        None,
    )
    assert response.model_id == "gemini-test"


def test_generate_rejects_invalid_json_against_the_pydantic_contract() -> None:
    interaction = SimpleNamespace(status="completed", output_text='{"unexpected":true}')
    provider, _ = make_provider(interaction)

    with pytest.raises(LLMInvalidResponseError):
        asyncio.run(provider.generate(messages(), AnalysisResult, LLMGenerationConfig()))


def test_generate_rejects_incomplete_or_empty_provider_output() -> None:
    for interaction in (
        SimpleNamespace(status="incomplete", output_text='{"summary":"partial"}'),
        SimpleNamespace(status="completed", output_text=None),
    ):
        provider, _ = make_provider(interaction)
        with pytest.raises(LLMInvalidResponseError):
            asyncio.run(provider.generate(messages(), AnalysisResult, LLMGenerationConfig()))


def test_generate_classifies_incomplete_interaction_separately() -> None:
    provider, _ = make_provider(SimpleNamespace(status="incomplete", output_text=""))

    with pytest.raises(LLMOutputIncompleteError):
        asyncio.run(provider.generate(messages(), AnalysisResult, LLMGenerationConfig()))


def test_generate_classifies_rate_limit_without_exposing_provider_message() -> None:
    class SDKRateLimitError(Exception):
        code = 429

    provider, _ = make_provider(error=SDKRateLimitError("private provider response"))

    with pytest.raises(LLMRateLimitError) as raised:
        asyncio.run(provider.generate(messages(), AnalysisResult, LLMGenerationConfig()))

    assert "private provider response" not in str(raised.value)
    assert "private provider response" not in "".join(traceback.format_exception(raised.value))


def test_generate_classifies_provider_timeout_and_unavailable_errors() -> None:
    class SDKTimeoutError(Exception):
        code = 504

    class SDKServerError(Exception):
        status_code = 503

    for error, expected in (
        (SDKTimeoutError(), LLMTimeoutError),
        (SDKServerError(), LLMUnavailableError),
    ):
        provider, _ = make_provider(error=error)
        with pytest.raises(expected):
            asyncio.run(provider.generate(messages(), AnalysisResult, LLMGenerationConfig()))


@pytest.mark.parametrize(
    ("code", "status", "expected"),
    [
        (400, "INVALID_ARGUMENT", LLMInvalidRequestError),
        (401, "UNAUTHENTICATED", LLMAuthenticationError),
        (403, "PERMISSION_DENIED", LLMAccessDeniedError),
        (404, "NOT_FOUND", LLMModelUnavailableError),
        (422, "UNRECOGNIZED_STATUS", LLMRequestRejectedError),
    ],
)
def test_generate_classifies_rejections_without_exposing_provider_details(
    code: int, status: str, expected: type[Exception]
) -> None:
    class SDKRequestError(Exception):
        def __init__(self) -> None:
            super().__init__("private provider payload with synthetic story content")
            self.code = code
            self.status = status

    provider, _ = make_provider(error=SDKRequestError())

    with pytest.raises(expected) as raised:
        asyncio.run(provider.generate(messages(), AnalysisResult, LLMGenerationConfig()))

    assert "private provider payload" not in str(raised.value)
    assert "synthetic story content" not in "".join(traceback.format_exception(raised.value))


def test_generate_enforces_total_async_timeout() -> None:
    class SlowInteractions:
        async def create(self, **_: Any) -> Any:
            await asyncio.sleep(0.05)

    provider = GeminiProvider(
        api_key="test-key",
        model="gemini-test",
        client=SimpleNamespace(interactions=SlowInteractions()),
    )

    with pytest.raises(LLMTimeoutError):
        asyncio.run(
            provider.generate(
                messages(),
                AnalysisResult,
                LLMGenerationConfig(timeout_seconds=0.001),
            )
        )


def test_generate_rejects_missing_user_message_before_calling_provider() -> None:
    provider, client = make_provider()

    with pytest.raises(LLMRequestRejectedError):
        asyncio.run(
            provider.generate(
                [LLMMessage(role="system", content="System only")],
                AnalysisResult,
                LLMGenerationConfig(),
            )
        )

    assert client.kwargs is None


def test_provider_http_options_disable_sdk_retries() -> None:
    types = SimpleNamespace(
        HttpRetryOptions=lambda *, attempts: SimpleNamespace(attempts=attempts),
        HttpOptions=lambda *, retry_options: SimpleNamespace(retry_options=retry_options),
    )

    http_options = GeminiProvider._build_http_options(types)

    assert http_options.retry_options.attempts == 1
