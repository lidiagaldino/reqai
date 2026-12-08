from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AnalysisStatus(StrEnum):
    PROCESSANDO = "PROCESSANDO"
    CONCLUIDA = "CONCLUIDA"
    FALHA = "FALHA"


class AnalysisSeverity(StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class AnalysisEvidenceSource(StrEnum):
    TITLE = "title"
    STORY = "story"
    CONTEXT = "context"


class AnalysisEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    source: AnalysisEvidenceSource
    quote: str = Field(min_length=1, max_length=2_000)


class QualityDimension(StrEnum):
    CLARITY = "CLARITY"
    COMPLETENESS = "COMPLETENESS"
    CONSISTENCY = "CONSISTENCY"
    TESTABILITY = "TESTABILITY"
    ATOMICITY = "ATOMICITY"


class RequirementQuality(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    dimension: QualityDimension
    score: int | None = Field(ge=1, le=5)
    justification: str = Field(min_length=1, max_length=1_000)
    evidence: list[AnalysisEvidence] = Field(default_factory=list, max_length=10)


class IssueType(StrEnum):
    AMBIGUITY = "AMBIGUITY"
    VAGUENESS = "VAGUENESS"
    OMISSION = "OMISSION"
    INCONSISTENCY = "INCONSISTENCY"
    UNTESTABLE = "UNTESTABLE"
    NON_ATOMIC = "NON_ATOMIC"


class RequirementIssue(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(pattern=r"^I[1-9][0-9]{0,2}$")
    type: IssueType
    severity: AnalysisSeverity
    evidence: list[AnalysisEvidence] = Field(default_factory=list, max_length=10)
    missing_information: str | None = Field(default=None, max_length=2_000)
    description: str = Field(min_length=1, max_length=2_000)
    impact: str = Field(min_length=1, max_length=2_000)
    suggestion: str = Field(min_length=1, max_length=2_000)


class CriterionOrigin(StrEnum):
    EXPLICIT = "EXPLICIT"
    INFERRED = "INFERRED"
    SUGGESTED = "SUGGESTED"


class AcceptanceCriterion(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(pattern=r"^C[1-9][0-9]{0,2}$")
    title: str = Field(min_length=1, max_length=500)
    given: list[str] = Field(min_length=1, max_length=10)
    when: str = Field(min_length=1, max_length=1_000)
    then: list[str] = Field(min_length=1, max_length=10)
    origin: CriterionOrigin
    evidence: list[AnalysisEvidence] = Field(default_factory=list, max_length=10)
    assumptions: list[str] = Field(default_factory=list, max_length=10)
    related_issue_ids: list[str] = Field(default_factory=list, max_length=50)


class RiskCategory(StrEnum):
    TECHNICAL = "TECHNICAL"
    BUSINESS = "BUSINESS"
    SECURITY = "SECURITY"
    PRIVACY = "PRIVACY"
    OPERATIONAL = "OPERATIONAL"
    FINANCIAL = "FINANCIAL"


class RequirementRisk(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(pattern=r"^R[1-9][0-9]{0,2}$")
    category: RiskCategory
    description: str = Field(min_length=1, max_length=2_000)
    impact: str = Field(min_length=1, max_length=2_000)
    severity: AnalysisSeverity
    justification: str = Field(min_length=1, max_length=2_000)
    mitigation: str = Field(min_length=1, max_length=2_000)
    related_issue_ids: list[str] = Field(default_factory=list, max_length=50)


class ClarificationQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(pattern=r"^Q[1-9][0-9]{0,2}$")
    issue_ids: list[str] = Field(default_factory=list, max_length=50)
    question: str = Field(min_length=1, max_length=2_000)
    blocking_suggested: bool


class AnalysisResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    summary: str = Field(min_length=1, max_length=4_000)
    limitations: list[str] = Field(default_factory=list, max_length=20)
    quality: list[RequirementQuality] = Field(min_length=5, max_length=5)
    issues: list[RequirementIssue] = Field(default_factory=list, max_length=50)
    criteria: list[AcceptanceCriterion] = Field(default_factory=list, max_length=50)
    risks: list[RequirementRisk] = Field(default_factory=list, max_length=50)
    questions: list[ClarificationQuestion] = Field(default_factory=list, max_length=50)

    @model_validator(mode="after")
    def validate_dimensions_and_ids(self) -> "AnalysisResult":
        dimensions = [item.dimension for item in self.quality]
        if set(dimensions) != set(QualityDimension) or len(set(dimensions)) != 5:
            raise ValueError("Exactly the five unique quality dimensions are required.")
        for entries in (self.issues, self.criteria, self.risks, self.questions):
            identifiers = [item.id for item in entries]
            if len(identifiers) != len(set(identifiers)):
                raise ValueError("IDs must be unique within each result collection.")
        issue_ids = {item.id for item in self.issues}
        if any(
            item.origin == CriterionOrigin.EXPLICIT and not item.evidence
            for item in self.criteria
        ):
            raise ValueError("Explicit criteria require evidence.")
        if any(not item.evidence and not item.missing_information for item in self.issues):
            raise ValueError("Issues without evidence must identify missing information.")
        references = [
            identifier
            for item in self.criteria
            for identifier in item.related_issue_ids
        ] + [
            identifier
            for item in self.risks
            for identifier in item.related_issue_ids
        ] + [identifier for item in self.questions for identifier in item.issue_ids]
        if any(identifier not in issue_ids for identifier in references):
            raise ValueError("Result references an issue that does not exist.")
        return self


@dataclass(frozen=True, slots=True)
class AnalysisSnapshot:
    requirement_id: str
    workspace_id: str
    version_id: str
    version_number: int
    content_hash: str
    title: str
    story: str
    context: str


@dataclass(frozen=True, slots=True)
class AnalysisExecution:
    id: str
    requirement_id: str
    version_id: str
    requested_by: str
    status: AnalysisStatus
    result: AnalysisResult | None
    error_code: str | None
    error_message: str | None
    provider: str
    model_id: str
    prompt_version: str
    schema_version: str
    strategy: str
    tokens_in: int | None
    tokens_out: int | None
    latency_ms: int | None
    started_at: datetime
    finished_at: datetime | None
    is_fake: bool


@dataclass(frozen=True, slots=True)
class PreparedAnalysis:
    analysis: AnalysisExecution
    should_execute: bool
