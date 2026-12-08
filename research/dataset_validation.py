"""Offline schema and integrity checks for the B02 synthetic dataset."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

SCHEMA_DIALECT = "https://json-schema.org/draft/2020-12/schema"
SAMPLE_ID_PATTERN = r"^B02-(DEV|EVAL)-\d{3}$"
ENTITY_ID_PATTERN = r"^B02-(DEV|EVAL)-\d{3}-(R|I|C|K|Q)\d{2}$"
DIMENSIONS = {
    "CLARITY",
    "COMPLETENESS",
    "CONSISTENCY",
    "TESTABILITY",
    "ATOMICITY",
}
EXPECTED_HASH_FILES = {
    "datasets/dev.jsonl",
    "datasets/evaluation.jsonl",
    "datasets/story.schema.json",
    "annotations/references.jsonl",
    "annotations/reference.schema.json",
    "annotations/annotation-protocol.md",
    "annotations/quality-rubric-v1.md",
    "DATASET_REVIEW.md",
    "../docs/EXPERIMENT_PROTOCOL.md",
}


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ConfirmedRule(StrictModel):
    id: str = Field(pattern=ENTITY_ID_PATTERN)
    text: str = Field(min_length=1, max_length=2_000)


class ConfirmedAnswer(StrictModel):
    id: str = Field(pattern=ENTITY_ID_PATTERN)
    question_id: str = Field(pattern=ENTITY_ID_PATTERN)
    text: str = Field(min_length=1, max_length=2_000)


class StorySample(StrictModel):
    id: str = Field(pattern=SAMPLE_ID_PATTERN)
    split: Literal["dev", "evaluation"]
    category: Literal["development_example", "simple", "complex", "problematic"]
    domain: str = Field(min_length=3, max_length=80)
    title: str = Field(min_length=1, max_length=150)
    story: str = Field(min_length=1, max_length=10_000)
    context: str = Field(max_length=20_000)
    confirmed_rules: list[ConfirmedRule]
    confirmed_answers: list[ConfirmedAnswer]
    locale: Literal["pt-BR"]
    schema_version: Literal["1.0"]

    @model_validator(mode="after")
    def validate_split_and_category(self) -> StorySample:
        if self.split == "dev" and self.category != "development_example":
            raise ValueError("dev samples must use category development_example")
        if self.split == "evaluation" and self.category == "development_example":
            raise ValueError("evaluation samples need simple, complex, or problematic category")
        if self.id.startswith("B02-DEV-") != (self.split == "dev"):
            raise ValueError("sample id prefix must match split")
        return self


class Evidence(StrictModel):
    source: Literal["title", "story", "context", "confirmed_rule"]
    quote: str = Field(min_length=1, max_length=2_000)
    source_id: Annotated[str, Field(pattern=ENTITY_ID_PATTERN)] | None = None

    @model_validator(mode="after")
    def validate_source_id(self) -> Evidence:
        if (self.source == "confirmed_rule") != (self.source_id is not None):
            raise ValueError("source_id is required only for confirmed_rule evidence")
        return self


class ExpectedRule(StrictModel):
    id: str = Field(pattern=ENTITY_ID_PATTERN)
    text: str = Field(min_length=1, max_length=2_000)
    evidence: list[Evidence] = Field(min_length=1)


class ExpectedIssue(StrictModel):
    id: str = Field(pattern=ENTITY_ID_PATTERN)
    type: Literal[
        "AMBIGUITY",
        "VAGUENESS",
        "OMISSION",
        "INCONSISTENCY",
        "UNTESTABLE",
        "NON_ATOMIC",
    ]
    severity: Literal["LOW", "MEDIUM", "HIGH"]
    evidence: list[Evidence]
    missing_information: str | None = Field(default=None, max_length=2_000)
    description: str = Field(min_length=1, max_length=2_000)
    impact: str = Field(min_length=1, max_length=2_000)
    suggestion: str = Field(min_length=1, max_length=2_000)

    @model_validator(mode="after")
    def require_missing_information_without_evidence(self) -> ExpectedIssue:
        if not self.evidence and not self.missing_information:
            raise ValueError("issues without literal evidence require missing_information")
        return self


class ExpectedCriterion(StrictModel):
    id: str = Field(pattern=ENTITY_ID_PATTERN)
    title: str = Field(min_length=1, max_length=200)
    given: list[str] = Field(min_length=1, max_length=20)
    when: str = Field(min_length=1, max_length=1_000)
    then: list[str] = Field(min_length=1, max_length=20)
    origin: Literal["EXPLICIT", "INFERRED", "SUGGESTED"]
    evidence: list[Evidence]
    assumptions: list[str]
    related_issue_ids: list[Annotated[str, Field(pattern=ENTITY_ID_PATTERN)]]


class ExpectedRisk(StrictModel):
    id: str = Field(pattern=ENTITY_ID_PATTERN)
    category: Literal[
        "TECHNICAL",
        "BUSINESS",
        "SECURITY",
        "PRIVACY",
        "OPERATIONAL",
        "FINANCIAL",
    ]
    description: str = Field(min_length=1, max_length=2_000)
    impact: str = Field(min_length=1, max_length=2_000)
    severity: Literal["LOW", "MEDIUM", "HIGH"]
    justification: str = Field(min_length=1, max_length=2_000)
    mitigation: str = Field(min_length=1, max_length=2_000)
    related_issue_ids: list[Annotated[str, Field(pattern=ENTITY_ID_PATTERN)]]


class ExpectedQuestion(StrictModel):
    id: str = Field(pattern=ENTITY_ID_PATTERN)
    issue_ids: list[Annotated[str, Field(pattern=ENTITY_ID_PATTERN)]] = Field(min_length=1)
    question: str = Field(min_length=1, max_length=1_000)
    blocking_suggested: bool


class QualityJudgment(StrictModel):
    dimension: Literal[
        "CLARITY",
        "COMPLETENESS",
        "CONSISTENCY",
        "TESTABILITY",
        "ATOMICITY",
    ]
    score: int | None = Field(ge=1, le=5)
    justification: str = Field(min_length=1, max_length=2_000)
    evidence: list[Evidence]


class HumanReview(StrictModel):
    mode: Literal["single_human_ai_assisted"]
    status: Literal["pending_human_review", "approved", "frozen"]
    reviewer_ref: str | None = Field(default=None, pattern=r"^reviewer-\d{2}$")
    reviewed_on: date | None = None
    decision: Literal["approved"] | None = None
    divergence_assessment: Literal["not_assessed_single_reviewer"]
    divergence_refs: list[str]

    @model_validator(mode="after")
    def validate_single_reviewer_decision(self) -> HumanReview:
        if self.status == "pending_human_review":
            if any((self.reviewer_ref, self.reviewed_on, self.decision)) or self.divergence_refs:
                raise ValueError("pending review cannot retain a completed reviewer decision")
            return self
        if not self.reviewer_ref or not self.reviewed_on or self.decision != "approved":
            raise ValueError(
                "single-reviewer approval requires reviewer_ref, reviewed_on, and approved decision"
            )
        if self.divergence_refs:
            raise ValueError(
                "single reviewer cannot register inter-rater divergences or adjudications"
            )
        return self


class ReferenceAnnotation(StrictModel):
    sample_id: str = Field(pattern=SAMPLE_ID_PATTERN)
    rubric_version: Literal["1.0"]
    revision_provenance: Literal["manual", "ai_assisted_proposal"]
    expected_rules: list[ExpectedRule]
    expected_issues: list[ExpectedIssue]
    expected_criteria: list[ExpectedCriterion]
    expected_risks: list[ExpectedRisk]
    expected_questions: list[ExpectedQuestion]
    expected_quality: list[QualityJudgment] = Field(min_length=5, max_length=5)
    expected_limitations: list[str]
    review: HumanReview

    @model_validator(mode="after")
    def validate_quality_dimensions(self) -> ReferenceAnnotation:
        actual = [judgment.dimension for judgment in self.expected_quality]
        if set(actual) != DIMENSIONS or len(set(actual)) != len(DIMENSIONS):
            raise ValueError(
                "expected_quality must contain each of the five dimensions exactly once"
            )
        return self


class ManifestCounts(StrictModel):
    dev: int = Field(ge=0)
    evaluation: int = Field(ge=0)
    simple: int = Field(ge=0)
    complex: int = Field(ge=0)
    problematic: int = Field(ge=0)


class DatasetManifest(StrictModel):
    dataset_id: Literal["reqai-b02-ptbr"]
    version: str = Field(pattern=r"^\d+\.\d+\.\d+$")
    gold_content_version: Literal["0.2.0"]
    created_on: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    locale: Literal["pt-BR"]
    provenance: Literal["synthetic_authored"]
    rubric_version: Literal["1.0"]
    reference_revision_provenance: Literal["manual", "ai_assisted_proposal"]
    review_protocol_version: Literal["2.1"]
    annotation_protocol_version: Literal["1.1"]
    review_mode: Literal["single_human_ai_assisted"]
    reviewer_count: Literal[1]
    reviewer_ref: str = Field(pattern=r"^reviewer-\d{2}$")
    reviewed_on: date
    interrater_agreement_assessed: Literal[False]
    methodological_limitations: list[
        Literal[
            "single_human_reviewer",
            "interrater_agreement_not_assessed",
            "ai_assisted_gold_drafting",
        ]
    ]
    reference_content_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    status: Literal["pending_human_review", "human_reviewed", "approved", "frozen"]
    inference_performed: Literal[False]
    model_output_used_as_reference: Literal[False]
    counts: ManifestCounts
    sha256: dict[str, str]

    @model_validator(mode="after")
    def validate_hash_paths(self) -> DatasetManifest:
        if set(self.sha256) != EXPECTED_HASH_FILES:
            raise ValueError("manifest sha256 keys must exactly match the B02 artifact list")
        if any(re.fullmatch(r"[a-f0-9]{64}", value) is None for value in self.sha256.values()):
            raise ValueError("manifest values must be lowercase SHA-256 digests")
        return self


class DatasetValidationError(ValueError):
    """Raised when one or more B02 dataset invariants fail."""


def _fail(message: str) -> None:
    raise DatasetValidationError(message)


def _load_jsonl(path: Path, model: type[BaseModel]) -> list[BaseModel]:
    rows: list[BaseModel] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as error:
        _fail(f"cannot read {path}: {error}")
    for line_number, line in enumerate(lines, start=1):
        if not line.strip():
            _fail(f"{path}:{line_number}: blank lines are not allowed in JSONL")
        try:
            value = json.loads(line)
            rows.append(model.model_validate(value))
        except (json.JSONDecodeError, ValidationError) as error:
            _fail(f"{path}:{line_number}: invalid {model.__name__}: {error}")
    return rows


def _normalized_text(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value).casefold()
    return " ".join(normalized.split())


def _evidence_text(evidence: Evidence, sample: StorySample) -> str | None:
    if evidence.source == "title":
        return sample.title
    if evidence.source == "story":
        return sample.story
    if evidence.source == "context":
        return sample.context
    rule = next(
        (item for item in sample.confirmed_rules if item.id == evidence.source_id),
        None,
    )
    return rule.text if rule else None


def _expect_substrings(evidence_items: list[Evidence], sample: StorySample, location: str) -> None:
    for evidence in evidence_items:
        source_text = _evidence_text(evidence, sample)
        if source_text is None:
            _fail(f"{location}: unknown confirmed_rule source_id {evidence.source_id}")
        if evidence.quote not in source_text:
            _fail(f"{location}: evidence is not a literal substring of {evidence.source}")


def _expect_unique_id(identifier: str, seen: set[str], location: str) -> None:
    if identifier in seen:
        _fail(f"{location}: duplicate identifier {identifier}")
    seen.add(identifier)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _validate_schemas(root: Path) -> None:
    schemas = (
        ("datasets/story.schema.json", StorySample),
        ("annotations/reference.schema.json", ReferenceAnnotation),
    )
    for relative_path, model in schemas:
        path = root / relative_path
        try:
            actual = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            _fail(f"cannot load JSON schema {path}: {error}")
        if actual.get("$schema") != SCHEMA_DIALECT:
            _fail(f"{relative_path} must declare the JSON Schema 2020-12 dialect")
        if actual.get("type") != "object" or actual.get("additionalProperties") is not False:
            _fail(f"{relative_path} must be a strict JSON object schema")
        properties = actual.get("properties")
        required = actual.get("required")
        model_required = {
            name for name, field in model.model_fields.items() if field.is_required()
        }
        if not isinstance(properties, dict) or set(properties) != set(model.model_fields):
            _fail(f"{relative_path} properties drifted from {model.__name__}")
        if not isinstance(required, list) or set(required) != model_required:
            _fail(f"{relative_path} required fields drifted from {model.__name__}")


def _validate_manifest(
    root: Path,
    counts: ManifestCounts,
    verify_hashes: bool,
) -> DatasetManifest:
    path = root / "manifest.json"
    try:
        manifest = DatasetManifest.model_validate_json(path.read_text(encoding="utf-8"))
    except (OSError, ValidationError) as error:
        _fail(f"invalid manifest {path}: {error}")
    except json.JSONDecodeError as error:
        _fail(f"invalid manifest JSON {path}: {error}")
    if manifest.counts != counts:
        _fail("manifest counts do not match loaded datasets")
    if verify_hashes:
        for relative_path, expected_digest in manifest.sha256.items():
            artifact_path = root / relative_path
            try:
                actual_digest = _sha256(artifact_path)
            except OSError as error:
                _fail(f"cannot hash {artifact_path}: {error}")
            if actual_digest != expected_digest:
                _fail(f"SHA-256 mismatch for {relative_path}")
    return manifest


def _validate_rubric_version(root: Path, rubric_version: str) -> None:
    rubric_path = root / "annotations" / "quality-rubric-v1.md"
    try:
        rubric = rubric_path.read_text(encoding="utf-8")
    except OSError as error:
        _fail(f"cannot read versioned quality rubric {rubric_path}: {error}")
    if f"Version: {rubric_version}" not in rubric.splitlines():
        _fail("versioned quality rubric does not declare the manifest rubric_version")


def validate_bundle(root: Path | None = None, *, verify_hashes: bool = True) -> ManifestCounts:
    """Validate B02 samples, references, generated schemas, relationships, and hashes."""
    artifact_root = root or Path(__file__).resolve().parent
    datasets_root = artifact_root / "datasets"
    annotations_root = artifact_root / "annotations"
    dev = _load_jsonl(datasets_root / "dev.jsonl", StorySample)
    evaluation = _load_jsonl(datasets_root / "evaluation.jsonl", StorySample)
    annotations = _load_jsonl(annotations_root / "references.jsonl", ReferenceAnnotation)

    if len(dev) != 2 or len(evaluation) != 6:
        _fail("B02 requires exactly 2 dev samples and 6 evaluation samples")
    samples = [*dev, *evaluation]
    if any(sample.split != "dev" for sample in dev):
        _fail("datasets/dev.jsonl contains a non-dev sample")
    if any(sample.split != "evaluation" for sample in evaluation):
        _fail("datasets/evaluation.jsonl contains a non-evaluation sample")

    categories = Counter(sample.category for sample in evaluation)
    expected_categories = {"simple": 2, "complex": 2, "problematic": 2}
    if dict(categories) != expected_categories:
        _fail(
            "evaluation category distribution must be "
            f"{expected_categories}; got {dict(categories)}"
        )

    sample_by_id: dict[str, StorySample] = {}
    seen_ids: set[str] = set()
    all_domains: set[str] = set()
    all_text: set[tuple[str, str]] = set()
    confirmed_rules_by_sample: dict[str, dict[str, ConfirmedRule]] = {}
    for sample in samples:
        _expect_unique_id(sample.id, seen_ids, "samples")
        sample_by_id[sample.id] = sample
        domain = _normalized_text(sample.domain)
        if domain in all_domains:
            _fail(f"{sample.id}: domain overlaps another sample ({sample.domain})")
        all_domains.add(domain)
        normalized_text = (_normalized_text(sample.title), _normalized_text(sample.story))
        if normalized_text in all_text:
            _fail(f"{sample.id}: title and story duplicate another sample")
        all_text.add(normalized_text)
        rule_map: dict[str, ConfirmedRule] = {}
        for rule in sample.confirmed_rules:
            _expect_unique_id(rule.id, seen_ids, f"{sample.id}.confirmed_rules")
            if not rule.id.startswith(f"{sample.id}-R"):
                _fail(f"{sample.id}: confirmed rule id must use its sample prefix")
            rule_map[rule.id] = rule
        answer_ids: set[str] = set()
        for answer in sample.confirmed_answers:
            _expect_unique_id(answer.id, seen_ids, f"{sample.id}.confirmed_answers")
            if answer.id in answer_ids:
                _fail(f"{sample.id}: duplicate confirmed answer {answer.id}")
            answer_ids.add(answer.id)
        confirmed_rules_by_sample[sample.id] = rule_map

    annotation_by_id: dict[str, ReferenceAnnotation] = {}
    for annotation in annotations:
        if annotation.sample_id in annotation_by_id:
            _fail(f"duplicate annotation for {annotation.sample_id}")
        annotation_by_id[annotation.sample_id] = annotation
    if set(annotation_by_id) != set(sample_by_id):
        _fail("references must cover each dev and evaluation sample exactly once")

    for sample_id, annotation in annotation_by_id.items():
        sample = sample_by_id[sample_id]
        expected_rule_ids: set[str] = set()
        for rule in annotation.expected_rules:
            if not rule.id.startswith(f"{sample_id}-R"):
                _fail(f"{sample_id}: expected rule id must use its sample prefix")
            if rule.id in expected_rule_ids:
                _fail(f"{sample_id}: duplicate expected rule {rule.id}")
            expected_rule_ids.add(rule.id)
            source_rule = confirmed_rules_by_sample[sample_id].get(rule.id)
            if source_rule is None:
                _expect_unique_id(rule.id, seen_ids, f"{sample_id}.expected_rules")
            if source_rule and source_rule.text != rule.text:
                _fail(f"{sample_id}: expected rule {rule.id} differs from confirmed input rule")
            _expect_substrings(rule.evidence, sample, f"{sample_id}.{rule.id}")
        if set(confirmed_rules_by_sample[sample_id]) - expected_rule_ids:
            _fail(f"{sample_id}: expected_rules omits a confirmed input rule")

        issue_ids: set[str] = set()
        for issue in annotation.expected_issues:
            _expect_unique_id(issue.id, seen_ids, f"{sample_id}.expected_issues")
            if not issue.id.startswith(f"{sample_id}-I"):
                _fail(f"{sample_id}: issue id must use its sample prefix")
            issue_ids.add(issue.id)
            _expect_substrings(issue.evidence, sample, f"{sample_id}.{issue.id}")
        for criterion in annotation.expected_criteria:
            _expect_unique_id(criterion.id, seen_ids, f"{sample_id}.expected_criteria")
            if not criterion.id.startswith(f"{sample_id}-C"):
                _fail(f"{sample_id}: criterion id must use its sample prefix")
            if not set(criterion.related_issue_ids) <= issue_ids:
                _fail(f"{sample_id}.{criterion.id}: unknown related issue id")
            _expect_substrings(criterion.evidence, sample, f"{sample_id}.{criterion.id}")
        for risk in annotation.expected_risks:
            _expect_unique_id(risk.id, seen_ids, f"{sample_id}.expected_risks")
            if not risk.id.startswith(f"{sample_id}-K"):
                _fail(f"{sample_id}: risk id must use its sample prefix")
            if not set(risk.related_issue_ids) <= issue_ids:
                _fail(f"{sample_id}.{risk.id}: unknown related issue id")
        for question in annotation.expected_questions:
            _expect_unique_id(question.id, seen_ids, f"{sample_id}.expected_questions")
            if not question.id.startswith(f"{sample_id}-Q"):
                _fail(f"{sample_id}: question id must use its sample prefix")
            if not set(question.issue_ids) <= issue_ids:
                _fail(f"{sample_id}.{question.id}: unknown issue id")
        for judgment in annotation.expected_quality:
            _expect_substrings(
                judgment.evidence,
                sample,
                f"{sample_id}.quality.{judgment.dimension}",
            )

    counts = ManifestCounts(
        dev=len(dev),
        evaluation=len(evaluation),
        simple=categories["simple"],
        complex=categories["complex"],
        problematic=categories["problematic"],
    )
    _validate_schemas(artifact_root)
    manifest = _validate_manifest(artifact_root, counts, verify_hashes)
    _validate_rubric_version(artifact_root, manifest.rubric_version)
    if any(annotation.rubric_version != manifest.rubric_version for annotation in annotations):
        _fail("reference rubric_version does not match the dataset manifest")
    if any(
        annotation.revision_provenance != manifest.reference_revision_provenance
        for annotation in annotations
    ):
        _fail("reference revision_provenance does not match the dataset manifest")
    if set(manifest.methodological_limitations) != {
        "single_human_reviewer",
        "interrater_agreement_not_assessed",
        "ai_assisted_gold_drafting",
    }:
        _fail("manifest must disclose the single-reviewer and AI-drafting limitations")
    review_path = annotations_root / "references.jsonl"
    try:
        reference_rows = [
            json.loads(line)
            for line in review_path.read_text(encoding="utf-8").splitlines()
        ]
    except (OSError, json.JSONDecodeError) as error:
        _fail(f"cannot read reference content for digest validation: {error}")
    content_rows = [
        {key: value for key, value in row.items() if key != "review"}
        for row in reference_rows
    ]
    canonical_content = json.dumps(
        content_rows, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    if hashlib.sha256(canonical_content).hexdigest() != manifest.reference_content_sha256:
        _fail("reference content digest differs from the approved gold content version")
    for annotation in annotations:
        review = annotation.review
        if review.mode != manifest.review_mode:
            _fail(f"{annotation.sample_id}: review mode differs from the manifest")
        if review.status in {"approved", "frozen"} and (
            review.reviewer_ref != manifest.reviewer_ref
            or review.reviewed_on != manifest.reviewed_on
        ):
            _fail(f"{annotation.sample_id}: reviewer/date differs from the manifest")
    review_statuses = {annotation.review.status for annotation in annotations}
    if manifest.status == "pending_human_review" and review_statuses != {"pending_human_review"}:
        _fail("pending manifest requires every annotation to remain pending human review")
    if manifest.status == "human_reviewed" and "pending_human_review" in review_statuses:
        _fail("human_reviewed manifest cannot contain pending annotations")
    if manifest.status == "approved" and review_statuses != {"approved"}:
        _fail("approved manifest requires every annotation to be approved")
    if manifest.status == "frozen" and review_statuses != {"frozen"}:
        _fail("frozen manifest requires every annotation to be frozen")
    return counts


if __name__ == "__main__":
    try:
        validated_counts = validate_bundle()
    except DatasetValidationError as error:
        raise SystemExit(f"B02 dataset validation failed: {error}") from error
    print(
        "B02 dataset valid: "
        f"dev={validated_counts.dev}, evaluation={validated_counts.evaluation}, "
        f"simple={validated_counts.simple}, complex={validated_counts.complex}, "
        f"problematic={validated_counts.problematic}. No inference performed."
    )
