from pydantic import BaseModel

from reqai.application.ports.llm_provider import (
    LLMGenerationConfig,
    LLMMessage,
    ProviderResponse,
)
from reqai.domain.analysis import AnalysisResult, QualityDimension, RequirementQuality


class DeterministicAnalysisProvider:
    """Explicit, non-AI provider used for local development and automated tests."""

    provider_name = "fake"
    model_id = "deterministic-analysis-v1"
    is_fake = True

    async def generate(
        self,
        messages: list[LLMMessage],
        schema: type[BaseModel],
        config: LLMGenerationConfig,
    ) -> ProviderResponse:
        result = AnalysisResult(
            summary="Resposta determinística de desenvolvimento; não é uma análise de IA.",
            limitations=[
                "O provider fake não avalia o conteúdo da história.",
                "Configure LLM_MODE=gemini para solicitar uma análise real.",
            ],
            quality=[
                RequirementQuality(
                    dimension=dimension,
                    score=None,
                    justification="Não avaliado pelo provider fake.",
                )
                for dimension in QualityDimension
            ],
        )
        return ProviderResponse(
            output=result,
            provider=self.provider_name,
            requested_model=self.model_id,
            model_id=self.model_id,
        )

    async def aclose(self) -> None:
        return None
