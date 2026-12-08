from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

ReviewStatus = Literal["pending", "independently_reviewed", "adjudicated"]
SupplementaryFindingStatus = Literal[
    "semantically_valid_additional",
    "unsupported_or_invalid",
    "duplicate",
]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class SemanticMatch(StrictModel):
    expected_id: str = Field(min_length=1)
    generated_id: str = Field(min_length=1)


class RuleCoverageDecision(StrictModel):
    expected_rule_id: str = Field(min_length=1)
    covered_by_generated_criteria: list[str]

    @property
    def covered(self) -> bool:
        return bool(self.covered_by_generated_criteria)


class CriterionSupportDecision(StrictModel):
    generated_id: str = Field(min_length=1)
    supported_or_labeled_as_hypothesis: bool


class AdditionalFindingReview(StrictModel):
    generated_id: str = Field(min_length=1)
    status: SupplementaryFindingStatus
    rationale: str = Field(min_length=1)
    evidence_quotes: list[str] = Field(min_length=1)


class EvaluationAnnotation(StrictModel):
    experiment_id: str
    attempt_id: str
    sample_id: str
    strategy: Literal["ZERO_SHOT", "FEW_SHOT"]
    review_status: ReviewStatus = "pending"
    reviewer_refs: list[str] = Field(default_factory=list)
    adjudicator_ref: str | None = None
    issue_matches: list[SemanticMatch] = Field(default_factory=list)
    unmatched_generated_issue_ids: list[str] = Field(default_factory=list)
    unmatched_expected_issue_ids: list[str] = Field(default_factory=list)
    supplementary_review_status: Literal["pending", "adjudicated"] = "pending"
    additional_finding_reviews: list[AdditionalFindingReview] = Field(default_factory=list)
    criterion_matches: list[SemanticMatch] = Field(default_factory=list)
    unmatched_generated_criterion_ids: list[str] = Field(default_factory=list)
    unmatched_expected_criterion_ids: list[str] = Field(default_factory=list)
    rule_coverage: list[RuleCoverageDecision] = Field(default_factory=list)
    criterion_support: list[CriterionSupportDecision] = Field(default_factory=list)
    factual_claims_reviewed: int | None = Field(default=None, ge=0)
    unsupported_factual_claims: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_review_and_claim_counts(self) -> EvaluationAnnotation:
        if self.review_status == "independently_reviewed" and len(set(self.reviewer_refs)) != 1:
            raise ValueError("independently reviewed annotations require one reviewer ref")
        if self.review_status == "adjudicated":
            if len(set(self.reviewer_refs)) < 2:
                raise ValueError("adjudicated annotations require two distinct reviewer refs")
            if not self.adjudicator_ref:
                raise ValueError("adjudicated annotations require an adjudicator ref")
            if self.factual_claims_reviewed is None or self.unsupported_factual_claims is None:
                raise ValueError("adjudicated annotations require factual claim counts")
        if (
            self.factual_claims_reviewed is not None
            and self.unsupported_factual_claims is not None
            and self.unsupported_factual_claims > self.factual_claims_reviewed
        ):
            raise ValueError("unsupported factual claims cannot exceed reviewed claims")
        supplementary_ids = [item.generated_id for item in self.additional_finding_reviews]
        if len(supplementary_ids) != len(set(supplementary_ids)):
            raise ValueError("supplementary finding reviews cannot contain duplicate generated ids")
        if self.supplementary_review_status == "adjudicated":
            if self.review_status != "adjudicated":
                raise ValueError("supplementary reviews require an adjudicated primary review")
            if set(supplementary_ids) != set(self.unmatched_generated_issue_ids):
                raise ValueError(
                    "adjudicated supplementary review must classify every unmatched generated issue"
                )
        elif self.additional_finding_reviews:
            raise ValueError("pending supplementary review cannot contain adjudicated decisions")
        return self

