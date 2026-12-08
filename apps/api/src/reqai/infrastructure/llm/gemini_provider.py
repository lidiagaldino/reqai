import asyncio
from typing import Any, NoReturn

from pydantic import BaseModel, ValidationError

from reqai.application.ports.llm_provider import (
    LLMAccessDeniedError,
    LLMAuthenticationError,
    LLMGenerationConfig,
    LLMInvalidRequestError,
    LLMInvalidResponseError,
    LLMMessage,
    LLMModelUnavailableError,
    LLMOutputIncompleteError,
    LLMOutputSchemaInvalidError,
    LLMProvider,
    LLMRateLimitError,
    LLMRequestRejectedError,
    LLMTimeoutError,
    LLMUnavailableError,
    ProviderResponse,
)

_PROVIDER_SCHEMA_ONLY_KEYWORDS = frozenset(
    {"default", "maxItems", "maxLength", "minItems", "minLength", "pattern"}
)


def _project_gemini_schema(value: Any) -> Any:
    """Keep the response structure; enforce all bounds locally with Pydantic."""
    if isinstance(value, dict):
        return {
            key: _project_gemini_schema(nested)
            for key, nested in value.items()
            if key not in _PROVIDER_SCHEMA_ONLY_KEYWORDS
        }
    if isinstance(value, list):
        return [_project_gemini_schema(item) for item in value]
    return value


class GeminiProvider(LLMProvider):
    provider_name = "gemini"

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        client: Any | None = None,
    ) -> None:
        if not api_key.strip():
            raise ValueError("A Gemini API key is required.")
        if not model.strip():
            raise ValueError("A Gemini model is required.")

        self.model = model.strip()
        self._client_owner: Any | None = None
        if client is None:
            self._client_owner = self._create_sdk_client(api_key)
            self._client = self._client_owner.aio
        else:
            self._client = client

    async def generate(
        self,
        messages: list[LLMMessage],
        schema: type[BaseModel],
        config: LLMGenerationConfig,
    ) -> ProviderResponse:
        system_instruction = "\n\n".join(
            message.content for message in messages if message.role == "system"
        )
        user_input = "\n\n".join(
            message.content for message in messages if message.role == "user"
        )
        if not user_input:
            raise LLMRequestRejectedError("At least one user message is required.")

        response_format = {
            "type": "text",
            "mime_type": "application/json",
            "schema": _project_gemini_schema(schema.model_json_schema()),
        }
        try:
            async with asyncio.timeout(config.timeout_seconds):
                interaction = await self._client.interactions.create(
                    model=self.model,
                    system_instruction=system_instruction or None,
                    input=user_input,
                    response_format=response_format,
                    generation_config={"max_output_tokens": config.max_output_tokens},
                    store=False,
                    timeout=config.timeout_seconds,
                    automatic_continuation=False,
                )
        except TimeoutError:
            raise LLMTimeoutError from None
        except Exception as exc:
            self._raise_provider_error(exc)

        status = getattr(interaction, "status", None)
        if status is not None and str(status).lower() != "completed":
            if str(status).lower() == "incomplete":
                raise LLMOutputIncompleteError from None
            raise LLMInvalidResponseError("The provider interaction did not complete.")

        output_text = getattr(interaction, "output_text", None)
        if not isinstance(output_text, str) or not output_text.strip():
            raise LLMInvalidResponseError("The provider returned no structured output.")

        try:
            parsed_output = schema.model_validate_json(output_text)
        except (ValidationError, ValueError, TypeError):
            raise LLMOutputSchemaInvalidError from None

        usage = getattr(interaction, "usage", None)
        requested_model = self.model
        returned_model = getattr(interaction, "model", None)

        return ProviderResponse(
            output=parsed_output,
            provider=self.provider_name,
            requested_model=requested_model,
            model_id=returned_model if isinstance(returned_model, str) else requested_model,
            input_tokens=self._token_count(usage, "total_input_tokens", "input_tokens"),
            output_tokens=self._token_count(usage, "total_output_tokens", "output_tokens"),
            total_tokens=self._token_count(usage, "total_tokens"),
        )

    async def aclose(self) -> None:
        if self._client_owner is not None:
            await self._client_owner.aio.aclose()
            self._client_owner = None

    @staticmethod
    def _create_sdk_client(api_key: str) -> Any:
        from google import genai
        from google.genai import types

        return genai.Client(
            api_key=api_key,
            http_options=GeminiProvider._build_http_options(types),
        )

    @staticmethod
    def _build_http_options(types: Any) -> Any:
        return types.HttpOptions(
            retry_options=types.HttpRetryOptions(attempts=1)
        )

    @staticmethod
    def _token_count(usage: Any, *fields: str) -> int | None:
        if usage is None:
            return None
        for field in fields:
            value = getattr(usage, field, None)
            if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
                return value
        return None

    @staticmethod
    def _raise_provider_error(error: Exception) -> NoReturn:
        status_code = getattr(error, "code", None)
        if not isinstance(status_code, int):
            status_code = getattr(error, "status_code", None)
        if not isinstance(status_code, int):
            response = getattr(error, "response", None)
            status_code = getattr(response, "status_code", None)

        status = getattr(error, "status", None)
        canonical_status = status.strip().upper() if isinstance(status, str) else ""
        if status_code == 429 or canonical_status in {"RESOURCE_EXHAUSTED", "TOO_MANY_REQUESTS"}:
            raise LLMRateLimitError from None
        if status_code in {408, 504}:
            raise LLMTimeoutError from None
        if status_code == 401 or canonical_status == "UNAUTHENTICATED":
            raise LLMAuthenticationError from None
        if status_code == 403 or canonical_status == "PERMISSION_DENIED":
            raise LLMAccessDeniedError from None
        if status_code == 404 or canonical_status == "NOT_FOUND":
            raise LLMModelUnavailableError from None
        if status_code == 400 or canonical_status == "INVALID_ARGUMENT":
            raise LLMInvalidRequestError from None
        if isinstance(status_code, int) and 400 <= status_code < 500:
            raise LLMRequestRejectedError from None
        raise LLMUnavailableError from None
