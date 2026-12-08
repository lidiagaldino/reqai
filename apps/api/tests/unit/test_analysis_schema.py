import asyncio

import pytest
from pydantic import ValidationError

from reqai.application.ports.llm_provider import LLMGenerationConfig
from reqai.application.use_cases.analyze_requirement import (
    AnalysisValidationError,
    validate_analysis_evidence,
)
from reqai.domain.analysis import (
    AnalysisResult,
    QualityDimension,
    RequirementQuality,
)
from reqai.infrastructure.llm.structured_fake_provider import DeterministicAnalysisProvider


def test_structured_fake_provider_returns_valid_analysis_without_network() -> None:
    provider = DeterministicAnalysisProvider()
    response = asyncio.run(provider.generate([], AnalysisResult, LLMGenerationConfig()))

    assert response.provider == "fake"
    assert response.model_id == "deterministic-analysis-v1"
    assert isinstance(response.output, AnalysisResult)
    assert response.output.limitations
    assert {item.dimension for item in response.output.quality} == set(QualityDimension)


def test_analysis_requires_exactly_five_unique_quality_dimensions() -> None:
    with pytest.raises(ValidationError):
        AnalysisResult(
            summary="Resumo",
            quality=[
                RequirementQuality(
                    dimension=QualityDimension.CLARITY,
                    score=3,
                    justification="Base suficiente.",
                )
                for _ in range(5)
            ],
        )


def test_analysis_rejects_evidence_that_is_not_a_literal_version_quote() -> None:
    result = AnalysisResult(
        summary="Resumo",
        quality=[
            RequirementQuality(
                dimension=dimension,
                score=3,
                justification="Avaliação",
            )
            for dimension in QualityDimension
        ],
        issues=[
            {
                "id": "I1",
                "type": "AMBIGUITY",
                "severity": "MEDIUM",
                "evidence": [{"source": "story", "quote": "texto inventado"}],
                "description": "Termo ambíguo.",
                "impact": "Implementações diferentes.",
                "suggestion": "Especificar o termo.",
            }
        ],
    )

    with pytest.raises(AnalysisValidationError):
        validate_analysis_evidence(
            result,
            {"title": "Acesso", "story": "Como usuário, quero entrar.", "context": ""},
        )
