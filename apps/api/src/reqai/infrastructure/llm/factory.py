from reqai.application.ports.analysis_provider import AnalysisProvider
from reqai.application.ports.llm_provider import LLMProvider
from reqai.infrastructure.llm.fake_provider import DeterministicFakeProvider
from reqai.infrastructure.llm.gemini_provider import GeminiProvider
from reqai.infrastructure.llm.structured_fake_provider import DeterministicAnalysisProvider
from reqai.infrastructure.settings import Settings


def build_analysis_provider(settings: Settings) -> AnalysisProvider:
    if settings.llm_mode == "fake":
        return DeterministicFakeProvider()
    raise RuntimeError("The analysis workflow is not implemented in this bootstrap.")


def build_llm_provider(settings: Settings) -> LLMProvider | None:
    if settings.llm_mode == "fake":
        return None

    api_key = settings.gemini_api_key.get_secret_value() if settings.gemini_api_key else ""
    if not api_key.strip():
        raise RuntimeError("GEMINI_API_KEY is required when LLM_MODE=gemini.")
    if not settings.gemini_model.strip():
        raise RuntimeError("GEMINI_MODEL is required when LLM_MODE=gemini.")

    return GeminiProvider(api_key=api_key, model=settings.gemini_model)


def build_analysis_llm_provider(settings: Settings) -> LLMProvider:
    if settings.llm_mode == "fake":
        return DeterministicAnalysisProvider()
    provider = build_llm_provider(settings)
    if provider is None:
        raise RuntimeError("No analysis provider is configured.")
    return provider

