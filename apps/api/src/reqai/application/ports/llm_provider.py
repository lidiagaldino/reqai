from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field


class LLMMessage(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    role: Literal["system", "user"]
    content: str = Field(min_length=1)


class LLMGenerationConfig(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    max_output_tokens: int = Field(default=2000, gt=0)
    timeout_seconds: float = Field(default=60, gt=0)


class ProviderResponse(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", arbitrary_types_allowed=True)

    output: BaseModel
    provider: str = Field(min_length=1)
    requested_model: str
    model_id: str
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    total_tokens: int | None = Field(default=None, ge=0)


class LLMProviderError(Exception):
    code = "LLM_PROVIDER_ERROR"
    public_message = "The analysis provider could not complete the request."


class LLMRateLimitError(LLMProviderError):
    code = "LLM_RATE_LIMITED"
    public_message = "The analysis provider rate limit was reached. Try again later."


class LLMTimeoutError(LLMProviderError):
    code = "LLM_TIMEOUT"
    public_message = "The analysis provider timed out. Try again explicitly."


class LLMUnavailableError(LLMProviderError):
    code = "LLM_UNAVAILABLE"
    public_message = "The analysis provider is temporarily unavailable."


class LLMRequestRejectedError(LLMProviderError):
    code = "LLM_REQUEST_REJECTED"
    public_message = "The analysis provider rejected the request. Check model and request settings."


class LLMInvalidRequestError(LLMProviderError):
    code = "LLM_INVALID_REQUEST"
    public_message = "Gemini rejected the request parameters or structured output schema."


class LLMAuthenticationError(LLMProviderError):
    code = "LLM_AUTHENTICATION_FAILED"
    public_message = "Gemini rejected the configured API credentials."


class LLMAccessDeniedError(LLMProviderError):
    code = "LLM_ACCESS_DENIED"
    public_message = "The Gemini project is not authorized to use this model or API."


class LLMModelUnavailableError(LLMProviderError):
    code = "LLM_MODEL_UNAVAILABLE"
    public_message = "The configured Gemini model was not found or is unavailable."


class LLMInvalidResponseError(LLMProviderError):
    code = "LLM_INVALID_RESPONSE"
    public_message = "The analysis provider returned an invalid response."


class LLMOutputIncompleteError(LLMInvalidResponseError):
    code = "LLM_OUTPUT_INCOMPLETE"
    public_message = "The analysis provider did not finish generating the structured output."


class LLMOutputSchemaInvalidError(LLMInvalidResponseError):
    code = "LLM_OUTPUT_SCHEMA_INVALID"
    public_message = "The analysis provider output did not match the required schema."


class LLMOutputEvidenceInvalidError(LLMInvalidResponseError):
    code = "LLM_OUTPUT_EVIDENCE_INVALID"
    public_message = (
        "The analysis provider returned evidence that does not match the requirement snapshot."
    )


class LLMProvider(Protocol):
    async def generate(
        self,
        messages: list[LLMMessage],
        schema: type[BaseModel],
        config: LLMGenerationConfig,
    ) -> ProviderResponse: ...

    async def aclose(self) -> None: ...
