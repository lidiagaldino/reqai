"""Versioned models for single-human AI-assisted semantic review."""

from __future__ import annotations

import json
from datetime import date
from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, model_validator

from research.evaluation.models import (
    AdditionalFindingReview,
    CriterionSupportDecision,
    RuleCoverageDecision,
    SemanticMatch,
)

ReviewMode = Literal["single_human_ai_assisted_post_collection"]
DecisionState = Literal["pending", "accept", "revise", "reject"]
ProposalAction = Literal["retain", "revise", "reject", "human_attention"]
T = TypeVar("T")


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ReviewItem(StrictModel, Generic[T]):
    proposed_value: T
    decision: DecisionState = "pending"
    human_value: T | None = None
    rationale: str = ""


class FactualClaimProposal(StrictModel):
    claim: str = Field(min_length=1)
    supported: bool
    rationale: str = Field(min_length=1)


class FactualClaimReview(StrictModel):
    proposed_value: FactualClaimProposal
    decision: DecisionState = "pending"
    human_supported: bool | None = None
    response_json_path: str = ""
    evidence_or_reason: str = ""


class ResponseProposal(StrictModel):
    blind_response_id: str = Field(pattern=r"^B10-R\d{3}$")
    criterion_matches: list[SemanticMatch]
    criterion_support: list[CriterionSupportDecision]
    factual_claims_reviewed: int = Field(ge=0)
    issue_matches: list[SemanticMatch]
    review_status: Literal["pending"]
    reviewer_ref: None
    rule_coverage: list[RuleCoverageDecision]
    unmatched_expected_criterion_ids: list[str]
    unmatched_expected_issue_ids: list[str]
    unmatched_generated_criterion_ids: list[str]
    unmatched_generated_issue_ids: list[str]
    unsupported_factual_claims: int = Field(ge=0)

    @model_validator(mode="after")
    def factual_counts_within_denominator(self) -> ResponseProposal:
        if self.unsupported_factual_claims > self.factual_claims_reviewed:
            raise ValueError("unsupported factual claims cannot exceed reviewed claims")
        return self


class ResponseItemReviews(StrictModel):
    issue_matches: list[ReviewItem[SemanticMatch]]
    criterion_matches: list[ReviewItem[SemanticMatch]]
    rule_coverage: list[ReviewItem[RuleCoverageDecision]]
    criterion_support: list[ReviewItem[CriterionSupportDecision]]
    unmatched_generated_issue_ids: list[ReviewItem[str]]
    unmatched_expected_issue_ids: list[ReviewItem[str]]
    unmatched_generated_criterion_ids: list[ReviewItem[str]]
    unmatched_expected_criterion_ids: list[ReviewItem[str]]
    factual_claims: list[FactualClaimReview]
    additional_finding_reviews: list[ReviewItem[AdditionalFindingReview]]


class HumanReviewState(StrictModel):
    status: Literal["pending_human_validation", "single_human_ai_assisted_approved"]
    reviewer_ref: str | None = None
    reviewed_on: date | None = None
    method_approval: Literal["approved"]
    response_decision: Literal["pending", "approved_as_proposed", "approved_with_exceptions"] = "pending"

    @model_validator(mode="after")
    def require_identity_only_after_review(self) -> HumanReviewState:
        approved = self.status == "single_human_ai_assisted_approved"
        if approved != (self.reviewer_ref is not None and self.reviewed_on is not None):
            raise ValueError("reviewer_ref and reviewed_on are required only for an approved review")
        if approved != (self.response_decision != "pending"):
            raise ValueError("approved review state and response_decision must agree")
        return self


class AssistedResponseForm(StrictModel):
    form_version: Literal["b12-assisted-review-proposal-v0.1"]
    blind_response_id: str = Field(pattern=r"^B10-R\d{3}$")
    provenance: Literal["ai_assisted_proposal"]
    review_mode: ReviewMode
    method_approval_record: Literal["method-approval-record.json"]
    human_review: HumanReviewState
    proposal: ResponseProposal
    claim_proposals: list[FactualClaimProposal]
    additional_finding_proposals: list[AdditionalFindingReview]
    item_reviews: ResponseItemReviews

    @model_validator(mode="after")
    def aligned_proposal_and_claims(self) -> AssistedResponseForm:
        if self.proposal.blind_response_id != self.blind_response_id:
            raise ValueError("proposal response id differs from form response id")
        if len(self.claim_proposals) != self.proposal.factual_claims_reviewed:
            raise ValueError("claim proposal count differs from factual_claims_reviewed")
        if len(self.item_reviews.factual_claims) != len(self.claim_proposals):
            raise ValueError("factual claim review count differs from proposal count")
        return self


PairDimension = Literal[
    "issue_equivalence",
    "criterion_equivalence",
    "question_equivalence",
    "risk_equivalence",
    "overall_semantic_equivalence",
]


class PairProposal(StrictModel):
    comparison_id: str = Field(pattern=r"^B10-P\d{3}$")
    criterion_equivalence: bool
    issue_equivalence: bool
    left_response_id: str = Field(pattern=r"^B10-R\d{3}$")
    observed_differences: list[str]
    overall_semantic_equivalence: bool
    question_equivalence: bool
    rationale: str
    review_status: Literal["pending"]
    reviewer_ref: None
    right_response_id: str = Field(pattern=r"^B10-R\d{3}$")
    risk_equivalence: bool


class PairDimensionReviews(StrictModel):
    issue_equivalence: ReviewItem[bool]
    criterion_equivalence: ReviewItem[bool]
    question_equivalence: ReviewItem[bool]
    risk_equivalence: ReviewItem[bool]
    overall_semantic_equivalence: ReviewItem[bool]
    observed_differences: ReviewItem[list[str]]


class PairReviewState(StrictModel):
    status: Literal["pending_human_validation", "single_human_ai_assisted_approved"]
    reviewer_ref: str | None = None
    reviewed_on: date | None = None
    method_approval: Literal["approved"]
    pair_decision: Literal["pending", "approved_as_proposed", "approved_with_exceptions"] = "pending"

    @model_validator(mode="after")
    def require_identity_only_after_review(self) -> PairReviewState:
        approved = self.status == "single_human_ai_assisted_approved"
        if approved != (self.reviewer_ref is not None and self.reviewed_on is not None):
            raise ValueError("reviewer_ref and reviewed_on are required only for an approved review")
        if approved != (self.pair_decision != "pending"):
            raise ValueError("approved review state and pair_decision must agree")
        return self


class AssistedPairForm(StrictModel):
    form_version: Literal["b12-assisted-pair-review-proposal-v0.1"]
    comparison_id: str = Field(pattern=r"^B10-P\d{3}$")
    blind_response_ids: list[str] = Field(min_length=2, max_length=2)
    provenance: Literal["ai_assisted_proposal"]
    review_mode: ReviewMode
    method_approval_record: Literal["method-approval-record.json"]
    human_review: PairReviewState
    proposal: PairProposal
    dimension_reviews: PairDimensionReviews

    @model_validator(mode="after")
    def aligned_pair_ids(self) -> AssistedPairForm:
        if self.proposal.comparison_id != self.comparison_id:
            raise ValueError("proposal comparison id differs from form comparison id")
        expected = [self.proposal.left_response_id, self.proposal.right_response_id]
        if self.blind_response_ids != expected:
            raise ValueError("blind response ids differ from canonical pair order")
        if len(set(self.blind_response_ids)) != 2:
            raise ValueError("a pair must contain two distinct responses")
        return self


class TechnicalDecision(StrictModel):
    item_ref: str = Field(min_length=1)
    parent_id: str = Field(min_length=1)
    scope: Literal["response", "pair"]
    decision_kind: Literal[
        "issue_matches",
        "criterion_matches",
        "rule_coverage",
        "criterion_support",
        "unmatched_generated_issue_ids",
        "unmatched_expected_issue_ids",
        "unmatched_generated_criterion_ids",
        "unmatched_expected_criterion_ids",
        "factual_claims",
        "additional_finding_reviews",
        "issue_equivalence",
        "criterion_equivalence",
        "question_equivalence",
        "risk_equivalence",
        "overall_semantic_equivalence",
        "observed_differences",
    ]
    provenance: Literal["ai_assisted_proposal"]
    original_value: Any
    recommended_value: Any
    recommendation: ProposalAction
    rationale: str = Field(min_length=1)
    source_refs: list[str] = Field(min_length=1)


class TechnicalReviewSet(StrictModel):
    schema_version: Literal["b12-assisted-review-set-v1.0"]
    experiment_id: Literal["b10-pilot-b021-20261206"]
    method_version: Literal["b12-assisted-semantic-review-v0.1"]
    review_visibility: Literal["blind"]
    provenance: Literal["ai_assisted_proposal"]
    source_sha256: dict[str, str]
    decisions: list[TechnicalDecision] = Field(min_length=307, max_length=307)

    @model_validator(mode="after")
    def unique_decision_refs(self) -> TechnicalReviewSet:
        refs = [item.item_ref for item in self.decisions]
        if len(refs) != len(set(refs)):
            raise ValueError("technical decision refs must be unique")
        response_count = sum(item.scope == "response" for item in self.decisions)
        pair_count = sum(item.scope == "pair" for item in self.decisions)
        if (response_count, pair_count) != (277, 30):
            raise ValueError("review set must contain 277 response and 30 pair decisions")
        return self


class CoverageQualification(StrictModel):
    """A blind note that a represented rule is only partially exercised."""

    item_ref: str = Field(pattern=r"^B10-R\d{3}/rule_coverage/B02-EVAL-\d{3}-R\d{2}$")
    qualification: Literal["partial"]
    rationale: str = Field(min_length=1)
    provenance: Literal["ai_assisted_proposal"]


class TechnicalReviewSetV2(StrictModel):
    schema_version: Literal["b12-assisted-review-set-v2.0"]
    experiment_id: Literal["b10-pilot-b021-20261206"]
    method_version: Literal["b12-assisted-semantic-review-v0.1"]
    review_visibility: Literal["blind"]
    provenance: Literal["ai_assisted_proposal"]
    supersedes_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    revision_scope: Literal["six_requested_decision_changes_plus_pairing_dependency"]
    coverage_interpretation: Literal["binary_presence_not_complete_scenario_coverage"]
    coverage_qualifications: list[CoverageQualification] = Field(min_length=1)
    source_sha256: dict[str, str]
    decisions: list[TechnicalDecision] = Field(min_length=307, max_length=307)

    @model_validator(mode="after")
    def validate_refs_and_coverage_qualifications(self) -> TechnicalReviewSetV2:
        refs = [item.item_ref for item in self.decisions]
        if len(refs) != len(set(refs)):
            raise ValueError("technical decision refs must be unique")
        response_count = sum(item.scope == "response" for item in self.decisions)
        pair_count = sum(item.scope == "pair" for item in self.decisions)
        if (response_count, pair_count) != (277, 30):
            raise ValueError("review set must contain 277 response and 30 pair decisions")
        by_ref = {item.item_ref: item for item in self.decisions}
        qualification_refs = [item.item_ref for item in self.coverage_qualifications]
        if len(qualification_refs) != len(set(qualification_refs)):
            raise ValueError("coverage qualification refs must be unique")
        for qualification in self.coverage_qualifications:
            decision = by_ref.get(qualification.item_ref)
            if decision is None or decision.decision_kind != "rule_coverage":
                raise ValueError("coverage qualification must refer to a rule_coverage decision")
            covered = decision.recommended_value.get("covered_by_generated_criteria", [])
            if not covered:
                raise ValueError("a partial coverage note requires at least one represented criterion")
        return self


class ApprovalException(StrictModel):
    """Human override of one proposed value, or a full factual-claim inventory."""

    item_ref: str = Field(min_length=1)
    final_value: Any
    rationale: str = Field(min_length=1)


class ConsolidatedApproval(StrictModel):
    schema_version: Literal["b12-assisted-approval-v1.0"]
    experiment_id: Literal["b10-pilot-b021-20261206"]
    method_version: Literal["b12-assisted-semantic-review-v0.1"]
    review_set_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    approval_scope: Literal["complete_review_set_with_itemized_exceptions"]
    status: Literal["pending_human_approval", "approved"]
    decision: Literal["pending", "approve_all", "approve_with_exceptions"]
    approval_source: Literal["explicit_user_confirmation"] | None = None
    approved_by_ref: str | None = None
    approved_on: date | None = None
    exceptions: list[ApprovalException] = Field(default_factory=list)

    @model_validator(mode="after")
    def approval_is_explicit_and_consistent(self) -> ConsolidatedApproval:
        approved = self.status == "approved"
        if approved != (self.decision in {"approve_all", "approve_with_exceptions"}):
            raise ValueError("approval status and decision disagree")
        if approved != (self.approved_by_ref is not None and self.approved_on is not None):
            raise ValueError("approval identity and date are required only after approval")
        if approved != (self.approval_source == "explicit_user_confirmation"):
            raise ValueError("approval requires an explicit user confirmation source")
        if self.decision == "pending" and self.exceptions:
            raise ValueError("pending approval cannot contain approved exceptions")
        if self.decision == "approve_all" and self.exceptions:
            raise ValueError("approve_all cannot contain exceptions")
        if self.decision == "approve_with_exceptions" and not self.exceptions:
            raise ValueError("approve_with_exceptions requires at least one exception")
        refs = [item.item_ref for item in self.exceptions]
        if len(refs) != len(set(refs)):
            raise ValueError("approval exceptions must have unique item refs")
        return self


class ConsolidatedApprovalV2(ConsolidatedApproval):
    schema_version: Literal["b12-assisted-approval-v2.0"]


class AssistedEvaluationAnnotation(StrictModel):
    """Evaluator input that truthfully records one human reviewer assisted by AI."""

    experiment_id: str
    attempt_id: str
    sample_id: str
    strategy: Literal["ZERO_SHOT", "FEW_SHOT"]
    review_status: Literal["single_human_ai_assisted_approved"]
    review_mode: ReviewMode
    provenance: Literal["ai_assisted_proposal"]
    approval_set_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    reviewer_ref: str = Field(min_length=1)
    reviewed_on: date
    issue_matches: list[SemanticMatch]
    unmatched_generated_issue_ids: list[str]
    unmatched_expected_issue_ids: list[str]
    criterion_matches: list[SemanticMatch]
    unmatched_generated_criterion_ids: list[str]
    unmatched_expected_criterion_ids: list[str]
    rule_coverage: list[RuleCoverageDecision]
    criterion_support: list[CriterionSupportDecision]
    factual_claims_reviewed: int = Field(ge=0)
    unsupported_factual_claims: int = Field(ge=0)
    supplementary_review_status: Literal["single_human_ai_assisted_approved"]
    additional_finding_reviews: list[AdditionalFindingReview] = Field(default_factory=list)

    @model_validator(mode="after")
    def factual_counts_consistent(self) -> AssistedEvaluationAnnotation:
        if self.unsupported_factual_claims > self.factual_claims_reviewed:
            raise ValueError("unsupported factual claims cannot exceed reviewed claims")
        return self


class AssistedPairAssessment(StrictModel):
    schema_version: Literal["b12-assisted-pair-assessment-v1.0"]
    experiment_id: Literal["b10-pilot-b021-20261206"]
    comparison_id: str = Field(pattern=r"^B10-P\d{3}$")
    blind_response_ids: list[str] = Field(min_length=2, max_length=2)
    left_attempt_id: str
    right_attempt_id: str
    left_strategy: Literal["ZERO_SHOT", "FEW_SHOT"]
    right_strategy: Literal["ZERO_SHOT", "FEW_SHOT"]
    review_status: Literal["single_human_ai_assisted_approved"]
    review_mode: ReviewMode
    provenance: Literal["ai_assisted_proposal"]
    approval_set_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    reviewer_ref: str = Field(min_length=1)
    reviewed_on: date
    issue_equivalence: bool
    criterion_equivalence: bool
    question_equivalence: bool
    risk_equivalence: bool
    overall_semantic_equivalence: bool
    observed_differences: list[str]
    rationale: str = Field(min_length=1)

    @model_validator(mode="after")
    def one_pair_and_two_strategies(self) -> AssistedPairAssessment:
        if len(set(self.blind_response_ids)) != 2:
            raise ValueError("pair assessment requires distinct blind response ids")
        if {self.left_strategy, self.right_strategy} != {"ZERO_SHOT", "FEW_SHOT"}:
            raise ValueError("pair assessment must compare one zero-shot and one few-shot response")
        return self


def write_schemas(destination: Any) -> list[Any]:
    """Write independent versioned schemas; never mutate the legacy schema."""
    from pathlib import Path

    root = Path(destination)
    root.mkdir(parents=True, exist_ok=True)
    models = (
        ("assisted-response-review-v1.schema.json", AssistedResponseForm),
        ("assisted-pair-review-v1.schema.json", AssistedPairForm),
        ("assisted-approval-v1.schema.json", ConsolidatedApproval),
        ("assisted-evaluation-v1.schema.json", AssistedEvaluationAnnotation),
        ("assisted-pair-assessment-v1.schema.json", AssistedPairAssessment),
        ("assisted-review-set-v1.schema.json", TechnicalReviewSet),
        ("assisted-approval-v2.schema.json", ConsolidatedApprovalV2),
        ("assisted-review-set-v2.schema.json", TechnicalReviewSetV2),
    )
    paths = []
    for filename, model in models:
        path = root / filename
        path.write_text(
            json.dumps(model.model_json_schema(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        paths.append(path)
    return paths
