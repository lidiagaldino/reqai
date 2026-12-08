import pytest
from pydantic import SecretStr

from reqai.infrastructure.llm import factory
from reqai.infrastructure.llm.factory import build_analysis_provider, build_llm_provider
from reqai.infrastructure.settings import Settings


def test_fake_is_the_default_provider() -> None:
    provider = build_analysis_provider(Settings(_env_file=None))

    assert provider.generate({"story": "synthetic"})["is_fake"] is True


def test_fake_mode_does_not_construct_a_real_llm_provider() -> None:
    assert build_llm_provider(Settings(_env_file=None)) is None


def test_gemini_mode_requires_an_api_key() -> None:
    settings = Settings(_env_file=None, llm_mode="gemini")

    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        build_llm_provider(settings)


def test_gemini_mode_builds_configured_provider_without_making_a_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    built: dict[str, str] = {}

    class ProviderStub:
        def __init__(self, *, api_key: str, model: str) -> None:
            built.update(api_key=api_key, model=model)

    monkeypatch.setattr(factory, "GeminiProvider", ProviderStub)
    settings = Settings(
        _env_file=None,
        llm_mode="gemini",
        gemini_api_key=SecretStr("local-test-key"),
        gemini_model="gemini-test-model",
    )

    provider = build_llm_provider(settings)

    assert isinstance(provider, ProviderStub)
    assert built == {"api_key": "local-test-key", "model": "gemini-test-model"}


def test_gemini_mode_requires_a_non_empty_model() -> None:
    settings = Settings(
        _env_file=None,
        llm_mode="gemini",
        gemini_api_key=SecretStr("local-test-key"),
        gemini_model=" ",
    )

    with pytest.raises(RuntimeError, match="GEMINI_MODEL"):
        build_llm_provider(settings)

