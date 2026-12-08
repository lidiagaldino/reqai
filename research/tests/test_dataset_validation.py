from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from pydantic import ValidationError

from research.dataset_validation import (
    DatasetValidationError,
    HumanReview,
    validate_bundle,
)

RESEARCH_ROOT = Path(__file__).resolve().parents[1]


def _copy_bundle(destination: Path) -> Path:
    copied_root = destination / "research"
    shutil.copytree(
        RESEARCH_ROOT,
        copied_root,
        ignore=shutil.ignore_patterns("tests", "__pycache__", ".pytest_cache"),
    )
    shutil.copytree(RESEARCH_ROOT.parent / "docs", destination / "docs")
    return copied_root


def test_b02_dataset_bundle_is_valid() -> None:
    counts = validate_bundle(RESEARCH_ROOT)

    assert counts.dev == 2
    assert counts.evaluation == 6
    assert counts.simple == 2
    assert counts.complex == 2
    assert counts.problematic == 2


def test_json_schema_files_validate_the_jsonl_artifacts() -> None:
    story_schema = json.loads(
        (RESEARCH_ROOT / "datasets" / "story.schema.json").read_text(encoding="utf-8")
    )
    reference_schema = json.loads(
        (RESEARCH_ROOT / "annotations" / "reference.schema.json").read_text(encoding="utf-8")
    )
    Draft202012Validator.check_schema(story_schema)
    Draft202012Validator.check_schema(reference_schema)

    for relative_path, schema in (
        ("datasets/dev.jsonl", story_schema),
        ("datasets/evaluation.jsonl", story_schema),
        ("annotations/references.jsonl", reference_schema),
    ):
        validator = Draft202012Validator(schema)
        rows = (RESEARCH_ROOT / relative_path).read_text(encoding="utf-8").splitlines()
        for line_number, line in enumerate(rows, start=1):
            errors = list(validator.iter_errors(json.loads(line)))
            assert not errors, f"{relative_path}:{line_number}: {errors}"


def test_rejects_invalid_story_schema(tmp_path: Path) -> None:
    root = _copy_bundle(tmp_path)
    dev_path = root / "datasets" / "dev.jsonl"
    lines = dev_path.read_text(encoding="utf-8").splitlines()
    lines[0] = lines[0].replace('"locale":"pt-BR"', '"locale":"en-US"')
    dev_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    with pytest.raises(DatasetValidationError, match="invalid StorySample"):
        validate_bundle(root, verify_hashes=False)


def test_rejects_duplicate_sample_identifier(tmp_path: Path) -> None:
    root = _copy_bundle(tmp_path)
    evaluation_path = root / "datasets" / "evaluation.jsonl"
    lines = evaluation_path.read_text(encoding="utf-8").splitlines()
    lines[1] = lines[1].replace('"B02-EVAL-002"', '"B02-EVAL-001"', 1)
    evaluation_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    with pytest.raises(DatasetValidationError, match="duplicate identifier"):
        validate_bundle(root, verify_hashes=False)


def test_rejects_domain_overlap_between_dev_and_evaluation(tmp_path: Path) -> None:
    root = _copy_bundle(tmp_path)
    evaluation_path = root / "datasets" / "evaluation.jsonl"
    lines = evaluation_path.read_text(encoding="utf-8").splitlines()
    lines[0] = lines[0].replace('"biblioteca digital"', '"agricultura de precisão"', 1)
    evaluation_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    with pytest.raises(DatasetValidationError, match="domain overlaps"):
        validate_bundle(root, verify_hashes=False)


def test_rejects_non_literal_reference_evidence(tmp_path: Path) -> None:
    root = _copy_bundle(tmp_path)
    reference_path = root / "annotations" / "references.jsonl"
    references = reference_path.read_text(encoding="utf-8")
    references = references.replace('"quote":"baixa"', '"quote":"temperatura"', 1)
    reference_path.write_text(references, encoding="utf-8")

    with pytest.raises(DatasetValidationError, match="evidence is not a literal substring"):
        validate_bundle(root, verify_hashes=False)


def test_rejects_question_reference_to_unknown_issue(tmp_path: Path) -> None:
    root = _copy_bundle(tmp_path)
    reference_path = root / "annotations" / "references.jsonl"
    references = reference_path.read_text(encoding="utf-8")
    references = references.replace(
        '"issue_ids":["B02-EVAL-005-I02"]',
        '"issue_ids":["B02-EVAL-005-I99"]',
        1,
    )
    reference_path.write_text(references, encoding="utf-8")

    with pytest.raises(DatasetValidationError, match="unknown issue id"):
        validate_bundle(root, verify_hashes=False)


def test_rejects_stale_manifest_hash(tmp_path: Path) -> None:
    root = _copy_bundle(tmp_path)
    dev_path = root / "datasets" / "dev.jsonl"
    lines = dev_path.read_text(encoding="utf-8").splitlines()
    lines[-1] = f"{lines[-1]} "
    dev_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    with pytest.raises(DatasetValidationError, match="SHA-256 mismatch"):
        validate_bundle(root)


def test_frozen_manifest_records_single_reviewer_methodology() -> None:
    manifest = json.loads((RESEARCH_ROOT / "manifest.json").read_text(encoding="utf-8"))

    assert manifest["inference_performed"] is False
    assert manifest["model_output_used_as_reference"] is False
    assert manifest["rubric_version"] == "1.0"
    assert manifest["reference_revision_provenance"] == "ai_assisted_proposal"
    assert manifest["gold_content_version"] == "0.2.0"
    assert manifest["review_protocol_version"] == "2.1"
    assert manifest["annotation_protocol_version"] == "1.1"
    assert manifest["review_mode"] == "single_human_ai_assisted"
    assert manifest["reviewer_count"] == 1
    assert manifest["reviewer_ref"] == "reviewer-01"
    assert manifest["interrater_agreement_assessed"] is False
    assert set(manifest["methodological_limitations"]) == {
        "single_human_reviewer",
        "interrater_agreement_not_assessed",
        "ai_assisted_gold_drafting",
    }
    assert manifest["status"] == "frozen"
    assert manifest["status"] in {
        "pending_human_review",
        "human_reviewed",
        "approved",
        "frozen",
    }


def test_all_references_record_the_same_single_human_approval() -> None:
    manifest = json.loads((RESEARCH_ROOT / "manifest.json").read_text(encoding="utf-8"))
    lines = (
        (RESEARCH_ROOT / "annotations" / "references.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    )

    assert len(lines) == 8
    for line in lines:
        reference = json.loads(line)
        assert reference["rubric_version"] == manifest["rubric_version"]
        assert reference["revision_provenance"] == "ai_assisted_proposal"
        assert reference["review"]["status"] == "frozen"
        assert reference["review"]["mode"] == manifest["review_mode"]
        assert reference["review"]["reviewer_ref"] == manifest["reviewer_ref"]
        assert reference["review"]["reviewed_on"] == manifest["reviewed_on"]
        assert reference["review"]["decision"] == "approved"
        assert reference["review"]["divergence_assessment"] == "not_assessed_single_reviewer"
        assert reference["review"]["divergence_refs"] == []


def test_single_reviewer_freeze_requires_pseudonym_date_and_approval() -> None:
    with pytest.raises(
        ValidationError, match="requires reviewer_ref, reviewed_on, and approved decision"
    ):
        HumanReview(
            status="frozen",
            mode="single_human_ai_assisted",
            divergence_assessment="not_assessed_single_reviewer",
            divergence_refs=[],
        )


def test_single_reviewer_mode_does_not_claim_adjudicated_divergences() -> None:
    with pytest.raises(
        ValidationError, match="single reviewer cannot register inter-rater divergences"
    ):
        HumanReview(
            status="frozen",
            mode="single_human_ai_assisted",
            reviewer_ref="reviewer-01",
            reviewed_on="2026-12-06",
            decision="approved",
            divergence_assessment="not_assessed_single_reviewer",
            divergence_refs=["div-001"],
        )


def test_pending_single_reviewer_cannot_keep_an_approval() -> None:
    with pytest.raises(
        ValidationError, match="pending review cannot retain a completed reviewer decision"
    ):
        HumanReview(
            status="pending_human_review",
            mode="single_human_ai_assisted",
            reviewer_ref="reviewer-01",
            reviewed_on="2026-12-06",
            decision="approved",
            divergence_assessment="not_assessed_single_reviewer",
            divergence_refs=[],
        )


def test_frozen_reference_content_matches_approved_v020_digest() -> None:
    manifest = json.loads((RESEARCH_ROOT / "manifest.json").read_text(encoding="utf-8"))
    references = [
        json.loads(line)
        for line in (RESEARCH_ROOT / "annotations" / "references.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    gold_content = [
        {key: value for key, value in row.items() if key != "review"} for row in references
    ]
    canonical = json.dumps(gold_content, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    assert manifest["reference_content_sha256"] == (
        "ec7582b4836876f5c3be68d41ed9b097b1090c980eb1c1c25140998bb71e403f"
    )
    assert (
        hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        == manifest["reference_content_sha256"]
    )
    assert manifest["sha256"]["datasets/dev.jsonl"] == (
        "5d7af0a813b6ab0edf3d69c37423285f88deedc8208ba326a72cea948ce2f343"
    )
    assert manifest["sha256"]["datasets/evaluation.jsonl"] == (
        "0f4083a12fce4178aef6af25e79380149953bf96809933f93a55c87c10e0928e"
    )


def test_manifest_hashes_cover_traceability_documents(tmp_path: Path) -> None:
    root = _copy_bundle(tmp_path)
    protocol_path = tmp_path / "docs" / "EXPERIMENT_PROTOCOL.md"
    protocol_path.write_text(
        protocol_path.read_text(encoding="utf-8") + "\nChanged.\n", encoding="utf-8"
    )

    with pytest.raises(
        DatasetValidationError, match="SHA-256 mismatch for ../docs/EXPERIMENT_PROTOCOL.md"
    ):
        validate_bundle(root)


def test_rejects_stale_versioned_rubric_hash(tmp_path: Path) -> None:
    root = _copy_bundle(tmp_path)
    rubric_path = root / "annotations" / "quality-rubric-v1.md"
    rubric_path.write_text(
        rubric_path.read_text(encoding="utf-8") + "\nChanged.\n", encoding="utf-8"
    )

    with pytest.raises(
        DatasetValidationError, match="SHA-256 mismatch for annotations/quality-rubric-v1.md"
    ):
        validate_bundle(root)
