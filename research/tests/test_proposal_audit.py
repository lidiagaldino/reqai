from __future__ import annotations

import json
from pathlib import Path

import pytest

from research.evaluation.proposal_audit import audit_package, build_human_forms

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "research/evaluation/packages/reqai-avaliacao-assistida.zip"


def test_proposal_archive_audits_without_semantic_approval() -> None:
    report = audit_package(PACKAGE, ROOT)

    assert report["status"] == "mechanically_consistent_proposals"
    assert report["errors"] == []
    assert report["official_semantic_results"] is False
    assert report["internal_blind_map_read"] is False
    assert report["counts"]["blind_responses"] == 11
    assert report["counts"]["pair_proposals"] == 5
    assert report["counts"]["unpaired_blind_responses"] == ["B10-R007"]
    assert report["counts"]["factual_claims_proposed"] == 93
    assert report["counts"]["nested_decision_objects_validated_against_existing_models"] == 112
    assert report["schema_checks"]["nested_current_model_objects"] == "pass"
    assert report["source_checks"]["criterion_evidence_quotes"] == {
        "literal_quotes": 32,
        "total_quotes": 32,
    }
    assert report["recalculated_proposal_counts"]["all_valid"]["tp"] == 9
    assert report["recalculated_proposal_counts"]["complete_pairs"]["facts"] == 82
    assert report["source_checks"]["output_records_are_one_to_one"] is True
    assert all(
        item["provenance"] == "ai_assisted_proposal"
        and item["status"] == "needs_human_confirmation"
        for item in report["human_review_focus"]
    )


def test_review_forms_are_itemized_pending_and_blind(tmp_path: Path) -> None:
    paths = build_human_forms(PACKAGE, tmp_path / "human-approval")
    response_rows = [json.loads(line) for line in paths[0].read_text().splitlines()]
    pair_rows = [json.loads(line) for line in paths[1].read_text().splitlines()]

    assert len(response_rows) == 11
    assert len(pair_rows) == 5
    assert paths[5].name == "method-approval-template.md"
    assert paths[6].name == "method-approval-record.json"
    method_record = json.loads(paths[6].read_text())
    assert method_record["status"] == "approved"
    assert method_record["classification_approval"] == "pending_human_validation"
    assert all(row["provenance"] == "ai_assisted_proposal" for row in response_rows + pair_rows)
    assert all(row["review_mode"] == "single_human_ai_assisted_post_collection" for row in response_rows + pair_rows)
    assert all(row["human_review"]["status"] == "pending_human_validation" for row in response_rows + pair_rows)
    assert all(row["human_review"]["reviewer_ref"] is None for row in response_rows + pair_rows)
    assert all(row["human_review"]["method_approval"] == "approved" for row in response_rows + pair_rows)
    assert all(
        item["decision"] == "pending"
        for row in response_rows
        for group in row["item_reviews"].values()
        for item in group
    )
    assert all(
        item["decision"] == "pending"
        for row in pair_rows
        for item in row["dimension_reviews"].values()
    )
    content = "\n".join(path.read_text() for path in paths)
    assert "blind-map.json" not in content
    assert '"strategy"' not in content
    assert '"attempt_id"' not in content


def test_review_form_builder_refuses_to_overwrite(tmp_path: Path) -> None:
    destination = tmp_path / "human-approval"
    destination.mkdir()
    (destination / "review.txt").write_text("in progress")

    with pytest.raises(FileExistsError):
        build_human_forms(PACKAGE, destination)
