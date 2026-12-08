from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from research.evaluation.assisted_models import (
    AssistedResponseForm,
    ConsolidatedApproval,
    ConsolidatedApprovalV2,
    TechnicalReviewSetV2,
)
from research.evaluation.assisted_review import (
    APPROVAL_FILE,
    APPROVAL_FILE_V1,
    BLIND_DIR,
    PACKAGE,
    REVIEW_DIR,
    TECHNICAL_HASH_V1,
    TECHNICAL_SET_V1,
    build_technical_set,
    convert_after_approval,
    prepare_revision_v2,
    validate_review_dir,
    write_schemas,
)
from research.evaluation.disclose_mapping import build_disclosure
from research.evaluation.models import RuleCoverageDecision

ROOT = Path(__file__).resolve().parents[2]
HUMAN_APPROVAL_DIR = ROOT / REVIEW_DIR / "human-approval"


def _prepare_v2_fixture(tmp_path: Path) -> tuple[Path, Path]:
    fixture_root = tmp_path / "workspace-fixture"
    source_paths = [
        REVIEW_DIR / TECHNICAL_SET_V1,
        REVIEW_DIR / TECHNICAL_HASH_V1,
        REVIEW_DIR / APPROVAL_FILE_V1,
        REVIEW_DIR / "consolidated-review-decisions-v1.md",
        REVIEW_DIR / "human-approval",
        PACKAGE,
        BLIND_DIR / "packet.json",
        BLIND_DIR / "pairs.jsonl",
        Path("research/manifest.json"),
        Path("research/annotations/references.jsonl"),
        Path("research/annotations/quality-rubric-v1.md"),
        Path("research/annotations/annotation-protocol.md"),
        Path("docs/EXPERIMENT_PROTOCOL.md"),
        Path("docs/specs/B12-assisted-semantic-review-v0.1.md"),
        Path("docs/specs/B12-assisted-review-tooling-v1.0.md"),
        Path("docs/specs/B12-assisted-review-decisions-v2.md"),
        Path("research/evaluation/README.md"),
        Path("research/evaluation/metrics.py"),
        Path("research/evaluation/assisted_review.py"),
        Path("research/evaluation/assisted_models.py"),
    ]
    for relative in source_paths:
        destination = fixture_root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.symlink_to(ROOT / relative, target_is_directory=relative.name == "human-approval")
    review_dir = fixture_root / REVIEW_DIR
    prepare_revision_v2(fixture_root, review_dir)
    return fixture_root, review_dir


def test_versioned_assisted_schemas_validate_existing_blind_forms(tmp_path: Path) -> None:
    schema_dir = tmp_path / "schemas"
    schemas = write_schemas(schema_dir)
    assert len(schemas) == 8
    for path in schemas:
        Draft202012Validator.check_schema(json.loads(path.read_text()))

    response_schema = json.loads(
        (schema_dir / "assisted-response-review-v1.schema.json").read_text()
    )
    pair_schema = json.loads((schema_dir / "assisted-pair-review-v1.schema.json").read_text())
    for line in (HUMAN_APPROVAL_DIR / "response-review-forms.jsonl").read_text().splitlines():
        if line.strip():
            Draft202012Validator(response_schema).validate(json.loads(line))
            AssistedResponseForm.model_validate_json(line)
    for line in (HUMAN_APPROVAL_DIR / "pair-review-forms.jsonl").read_text().splitlines():
        if line.strip():
            Draft202012Validator(pair_schema).validate(json.loads(line))

    revised_schema = json.loads((schema_dir / "assisted-review-set-v2.schema.json").read_text())
    assert revised_schema["properties"]["schema_version"]["const"] == "b12-assisted-review-set-v2.0"


def test_technical_review_set_covers_307_blind_decisions_without_strategy() -> None:
    review_set = build_technical_set(ROOT)
    assert len(review_set.decisions) == 307
    assert sum(item.scope == "response" for item in review_set.decisions) == 277
    assert sum(item.scope == "pair" for item in review_set.decisions) == 30
    assert review_set.review_visibility == "blind"
    assert review_set.provenance == "ai_assisted_proposal"
    assert all("strategy" not in item.model_dump() for item in review_set.decisions)
    assert any(item.recommendation == "human_attention" for item in review_set.decisions)


def test_pending_approval_validates_hash_and_never_opens_mapping(tmp_path: Path) -> None:
    fixture_root, review_dir = _prepare_v2_fixture(tmp_path)
    review_set, approval, responses, pairs = validate_review_dir(review_dir, fixture_root)
    assert isinstance(review_set, TechnicalReviewSetV2)
    assert isinstance(approval, ConsolidatedApprovalV2)
    assert len(review_set.decisions) == 307
    assert len(responses) == 11
    assert len(pairs) == 5
    assert approval.status == "pending_human_approval"
    assert approval.decision == "pending"
    assert approval.approved_by_ref is None
    assert approval.approved_on is None

    with pytest.raises(ValueError, match="human approval is pending"):
        convert_after_approval(
            review_dir,
            Path("/private/tmp/nonexistent-blind-map.json"),
            Path("/private/tmp/assisted-conversion-must-not-run"),
            fixture_root,
        )


def test_revision_v2_applies_only_requested_changes_and_preserves_v1(tmp_path: Path) -> None:
    fixture_root, review_dir = _prepare_v2_fixture(tmp_path)
    review_set, approval, _, _ = validate_review_dir(review_dir, fixture_root)
    old_hash = (review_dir / TECHNICAL_HASH_V1).read_text().split()[0]
    assert review_set.supersedes_sha256 == old_hash
    assert len(review_set.decisions) == 307
    assert review_set.provenance == "ai_assisted_proposal"
    assert approval.status == "pending_human_approval"
    assert approval.decision == "pending"

    decisions = {item.item_ref: item for item in review_set.decisions}
    for ref in (
        "B10-R001/criterion_support/C2",
        "B10-R001/factual_claims/003",
        "B10-R009/criterion_support/C3",
        "B10-R009/factual_claims/006",
    ):
        assert decisions[ref].recommendation == "retain"
        assert decisions[ref].recommended_value == decisions[ref].original_value
    assert decisions["B10-R007/unmatched_generated_criterion_ids/C2"].recommended_value == {
        "matched_expected_id": "B02-EVAL-003-C02"
    }
    assert decisions["B10-R007/unmatched_expected_criterion_ids/B02-EVAL-003-C02"].recommended_value == {
        "matched_generated_id": "C2"
    }
    r007_coverage = decisions["B10-R007/rule_coverage/B02-EVAL-003-R04"].recommended_value
    assert r007_coverage["covered_by_generated_criteria"] == ["C1", "C2"]
    assert any(
        item.item_ref == "B10-R007/rule_coverage/B02-EVAL-003-R04"
        and item.qualification == "partial"
        for item in review_set.coverage_qualifications
    )
    assert RuleCoverageDecision(
        expected_rule_id="B02-EVAL-003-R04",
        covered_by_generated_criteria=["C1", "C2"],
    ).covered
    assert all(item.provenance == "ai_assisted_proposal" for item in review_set.coverage_qualifications)
    assert (review_dir / TECHNICAL_SET_V1).read_bytes() == (ROOT / REVIEW_DIR / TECHNICAL_SET_V1).read_bytes()


def test_approval_model_rejects_unconfirmed_status() -> None:
    with pytest.raises(ValueError):
        ConsolidatedApproval.model_validate(
            {
                "schema_version": "b12-assisted-approval-v1.0",
                "experiment_id": "b10-pilot-b021-20261206",
                "method_version": "b12-assisted-semantic-review-v0.1",
                "review_set_sha256": "a" * 64,
                "approval_scope": "complete_review_set_with_itemized_exceptions",
                "status": "approved",
                "decision": "approve_all",
                "approved_by_ref": "reviewer-01",
                "approved_on": "2026-12-07",
            }
        )


def test_revealed_mapping_export_preserves_pairs_and_approval_hash() -> None:
    responses = []
    pairs = []
    for index in range(5):
        sample_id = f"B02-EVAL-{index + 1:03d}"
        left_id = f"B10-R{index * 2 + 1:03d}"
        right_id = f"B10-R{index * 2 + 2:03d}"
        responses.extend(
            [
                {
                    "blind_response_id": left_id,
                    "attempt_id": f"attempt-{left_id}",
                    "sample_id": sample_id,
                    "strategy": "ZERO_SHOT",
                },
                {
                    "blind_response_id": right_id,
                    "attempt_id": f"attempt-{right_id}",
                    "sample_id": sample_id,
                    "strategy": "FEW_SHOT",
                },
            ]
        )
        pairs.append(
            {
                "comparison_id": f"B10-P{index + 1:03d}",
                "sample_id": sample_id,
                "left_response_id": left_id,
                "left_strategy": "ZERO_SHOT",
                "right_response_id": right_id,
                "right_strategy": "FEW_SHOT",
            }
        )
    responses.append(
        {
            "blind_response_id": "B10-R011",
            "attempt_id": "attempt-B10-R011",
            "sample_id": "B02-EVAL-006",
            "strategy": "FEW_SHOT",
        }
    )
    disclosure = build_disclosure(
        {"experiment_id": "b10-pilot-b021-20261206", "responses": responses, "pairs": pairs},
        "a" * 64,
    )

    assert disclosure["schema_version"] == "b10-revealed-blind-map-v1.0"
    assert disclosure["approval_set_sha256"] == "a" * 64
    assert len(disclosure["responses"]) == 11
    assert len(disclosure["pairs"]) == 5
    assert disclosure["responses"][0]["blind_response_id"] == "B10-R001"

    pairs[0]["sample_id"] = "B02-EVAL-006"
    with pytest.raises(ValueError, match="invalid pair mapping"):
        build_disclosure(
            {"experiment_id": "b10-pilot-b021-20261206", "responses": responses, "pairs": pairs},
            "a" * 64,
        )


def test_pending_register_is_not_rewritten_by_validation(tmp_path: Path) -> None:
    fixture_root, review_dir = _prepare_v2_fixture(tmp_path)
    before = (review_dir / APPROVAL_FILE).read_bytes()
    validate_review_dir(review_dir, fixture_root)
    after = (review_dir / APPROVAL_FILE).read_bytes()
    assert after == before


def test_converter_accepts_only_synthetic_fixture_approval_and_resolves_match_exceptions(
    tmp_path: Path,
) -> None:
    """Use a temporary fixture approval; the real B10 register and map stay untouched."""
    fixture_root, prepared_review_dir = _prepare_v2_fixture(tmp_path)
    fixture_review = tmp_path / "review-fixture"
    shutil.copytree(prepared_review_dir, fixture_review)
    approval_path = fixture_review / APPROVAL_FILE
    approval = json.loads(approval_path.read_text())
    approval["status"] = "approved"
    approval["decision"] = "approve_with_exceptions"
    approval["approval_source"] = "explicit_user_confirmation"
    approval["approved_by_ref"] = "test-fixture-only"
    approval["approved_on"] = "2026-12-07"
    approval["exceptions"] = [
        {
            "item_ref": "B10-R007/unmatched_generated_criterion_ids/C2",
            "final_value": {"matched_expected_id": "B02-EVAL-003-C02"},
            "rationale": "Synthetic converter test only; not a study decision.",
        },
        {
            "item_ref": "B10-R007/unmatched_expected_criterion_ids/B02-EVAL-003-C02",
            "final_value": {"matched_generated_id": "C2"},
            "rationale": "Synthetic converter test only; not a study decision.",
        },
        {
            "item_ref": "B10-R011/factual_claims/inventory",
            "final_value": [
                {
                    "claim": "Synthetic atomic claim for converter test",
                    "supported": False,
                    "rationale": "Synthetic fixture value only.",
                }
            ],
            "rationale": "Synthetic converter test only; not a study decision.",
        },
    ]
    approval_path.write_text(json.dumps(approval, indent=2) + "\n")

    response_rows = [
        json.loads(line)
        for line in (fixture_review / "human-approval" / "response-review-forms.jsonl").read_text().splitlines()
        if line.strip()
    ]
    pair_rows = [
        json.loads(line)
        for line in (fixture_review / "human-approval" / "pair-review-forms.jsonl").read_text().splitlines()
        if line.strip()
    ]
    pair_strategy_by_response = {
        response_id: strategy
        for row in pair_rows
        for response_id, strategy in (
            (row["blind_response_ids"][0], "ZERO_SHOT"),
            (row["blind_response_ids"][1], "FEW_SHOT"),
        )
    }
    pair_sample_by_response = {
        response_id: f"fixture-pair-sample-{row['comparison_id']}"
        for row in pair_rows
        for response_id in row["blind_response_ids"]
    }
    synthetic_mapping = {
        "responses": [
            {
                "blind_response_id": row["blind_response_id"],
                "attempt_id": f"fixture-attempt-{index:02d}",
                "sample_id": pair_sample_by_response.get(
                    row["blind_response_id"], "fixture-unpaired-sample"
                ),
                "strategy": pair_strategy_by_response.get(
                    row["blind_response_id"], "ZERO_SHOT"
                ),
            }
            for index, row in enumerate(response_rows)
        ],
        "pairs": [
            {
                "comparison_id": row["comparison_id"],
                "left_response_id": row["blind_response_ids"][0],
                "right_response_id": row["blind_response_ids"][1],
                "left_strategy": "ZERO_SHOT",
                "right_strategy": "FEW_SHOT",
            }
            for row in pair_rows
        ],
    }
    mapping_path = tmp_path / "synthetic-map-fixture.json"
    mapping_path.write_text(json.dumps(synthetic_mapping))
    before_real_approval = (prepared_review_dir / APPROVAL_FILE).read_bytes()
    annotations, pair_assessments = convert_after_approval(
        fixture_review,
        mapping_path,
        tmp_path / "converted-fixture",
        fixture_root,
    )

    assert len(annotations) == 11
    assert len(pair_assessments) == 5
    r007 = next(item for item in annotations if item.sample_id == "fixture-unpaired-sample")
    r011 = next(
        item
        for item in annotations
        if item.provenance == "ai_assisted_proposal"
        and item.attempt_id == "fixture-attempt-10"
    )
    assert any(
        match.generated_id == "C2" and match.expected_id == "B02-EVAL-003-C02"
        for match in r007.criterion_matches
    )
    assert "C2" not in r007.unmatched_generated_criterion_ids
    assert "B02-EVAL-003-C02" not in r007.unmatched_expected_criterion_ids
    r007_waitlist_coverage = next(
        item for item in r007.rule_coverage if item.expected_rule_id == "B02-EVAL-003-R04"
    )
    assert r007_waitlist_coverage.covered_by_generated_criteria == ["C1", "C2"]
    assert (r011.factual_claims_reviewed, r011.unsupported_factual_claims) == (1, 1)
    assert all(item.provenance == "ai_assisted_proposal" for item in annotations)
    assert all(item.provenance == "ai_assisted_proposal" for item in pair_assessments)
    assert (prepared_review_dir / APPROVAL_FILE).read_bytes() == before_real_approval

