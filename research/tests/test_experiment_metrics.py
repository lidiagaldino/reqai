from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from pydantic import ValidationError

from research.evaluation.assisted_models import (
    AssistedEvaluationAnnotation,
    AssistedPairAssessment,
)
from research.evaluation.blinding import write_blind_package
from research.evaluation.metrics import aggregate_rows, evaluate_execution
from research.evaluation.models import (
    CriterionSupportDecision,
    EvaluationAnnotation,
    RuleCoverageDecision,
    SemanticMatch,
)
from research.evaluation.report import (
    build_report,
    initialize_annotations,
    load_annotations,
    write_exports,
)
from research.experiments.models import ExecutionRecord, ExperimentManifest
from research.experiments.runner import load_bundle


def _record(bundle, *, fake: bool = False, sample_index: int = 4) -> ExecutionRecord:
    sample = bundle.evaluation_samples[sample_index]
    return ExecutionRecord(
        experiment_id="metrics-test",
        attempt_id="attempt-1",
        sample_id=sample.id,
        category=sample.category,
        strategy="ZERO_SHOT",
        attempt=1,
        status="completed",
        provider="fake" if fake else "gemini",
        model_requested="fake-v1" if fake else "gemini-3.5-flash-lite",
        model_id="fake-v1" if fake else "gemini-3.5-flash-lite",
        prompt_version="v2-zero-shot",
        prompt_sha256="a" * 64,
        schema_version="v1",
        schema_sha256="b" * 64,
        generation_config={"max_output_tokens": 2000, "timeout_seconds": 60},
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
        latency_ms=125,
        input_tokens=None,
        output_tokens=None,
        total_tokens=None,
        output={
            "summary": "Resumo validado.",
            "limitations": [],
            "quality": [],
            "issues": [{"id": "I1"}, {"id": "I2"}],
            "criteria": [
                {
                    "id": "C1",
                    "given": ["Dado válido"],
                    "when": "Quando ocorre",
                    "then": ["Então concluído"],
                },
                {
                    "id": "C2",
                    "given": ["Dado válido"],
                    "when": "Quando ocorre",
                    "then": ["Então concluído"],
                },
            ],
            "risks": [],
            "questions": [],
        },
        error_code=None,
        is_fake=fake,
    )


def _adjudicated_annotation(record, reference) -> EvaluationAnnotation:
    expected_issues = [item.id for item in reference.expected_issues]
    expected_criteria = [item.id for item in reference.expected_criteria]
    expected_rules = [item.id for item in reference.expected_rules]
    return EvaluationAnnotation(
        experiment_id=record.experiment_id,
        attempt_id=record.attempt_id,
        sample_id=record.sample_id,
        strategy=record.strategy,
        review_status="adjudicated",
        reviewer_refs=["reviewer-a", "reviewer-b"],
        adjudicator_ref="reviewer-c",
        issue_matches=[SemanticMatch(expected_id=expected_issues[0], generated_id="I1")],
        unmatched_generated_issue_ids=["I2"],
        unmatched_expected_issue_ids=expected_issues[1:],
        criterion_matches=[SemanticMatch(expected_id=expected_criteria[0], generated_id="C1")],
        unmatched_generated_criterion_ids=["C2"],
        unmatched_expected_criterion_ids=expected_criteria[1:],
        rule_coverage=[
            RuleCoverageDecision(
                expected_rule_id=rule_id,
                covered_by_generated_criteria=["C1"] if index == 0 else [],
            )
            for index, rule_id in enumerate(expected_rules)
        ],
        criterion_support=[
            CriterionSupportDecision(generated_id="C1", supported_or_labeled_as_hypothesis=True),
            CriterionSupportDecision(generated_id="C2", supported_or_labeled_as_hypothesis=False),
        ],
        factual_claims_reviewed=4,
        unsupported_factual_claims=1,
    )


def test_metrics_use_one_to_one_human_matches_and_record_denominators() -> None:
    bundle = load_bundle()
    record = _record(bundle)
    sample = next(item for item in bundle.evaluation_samples if item.id == record.sample_id)
    reference = bundle.references[record.sample_id]
    row = evaluate_execution(record, sample, reference, _adjudicated_annotation(record, reference))

    assert row["issue_tp"] == 1
    assert row["issue_fp"] == 1
    assert row["issue_fn"] == len(reference.expected_issues) - 1
    assert row["precision"] == {"numerator": 1, "denominator": 2, "value": 0.5}
    assert row["recall"]["value"] == pytest.approx(1 / len(reference.expected_issues))
    assert row["f1"]["value"] == pytest.approx(2 / (len(reference.expected_issues) + 2))
    assert row["acceptance_criteria_coverage"] == {
        "numerator": 1,
        "denominator": len(reference.expected_criteria),
        "value": 1 / len(reference.expected_criteria),
    }
    assert row["reference_rule_coverage"]["value"] == pytest.approx(1 / 3)
    assert row["criterion_support_rate"]["value"] == 0.5
    assert row["bdd_validity"] == {"numerator": 2, "denominator": 2, "value": 1.0}
    assert row["hallucination_rate"] == {
        "numerator": 1,
        "denominator": 4,
        "value": 0.25,
    }


def test_zero_denominators_are_na_not_zero_scores() -> None:
    bundle = load_bundle()
    record = _record(bundle, sample_index=0)
    record = record.model_copy(
        update={
            "output": {
                **record.output,
                "issues": [],
                "criteria": [],
            }
        }
    )
    sample = next(item for item in bundle.evaluation_samples if item.id == record.sample_id)
    reference = bundle.references[record.sample_id].model_copy(
        update={"expected_issues": [], "expected_criteria": [], "expected_rules": []}
    )
    annotation = EvaluationAnnotation(
        experiment_id=record.experiment_id,
        attempt_id=record.attempt_id,
        sample_id=record.sample_id,
        strategy=record.strategy,
        review_status="adjudicated",
        reviewer_refs=["reviewer-a", "reviewer-b"],
        adjudicator_ref="reviewer-c",
        unmatched_expected_issue_ids=[],
        unmatched_expected_criterion_ids=[],
        rule_coverage=[],
        factual_claims_reviewed=0,
        unsupported_factual_claims=0,
    )

    row = evaluate_execution(record, sample, reference, annotation)
    assert row["precision"]["value"] is None
    assert row["recall"]["value"] is None
    assert row["f1"]["value"] is None
    assert row["acceptance_criteria_coverage"]["value"] is None
    assert row["bdd_validity"]["value"] is None
    assert row["hallucination_rate"]["value"] is None


def test_f1_is_zero_when_no_generated_issue_matches_a_nonempty_reference() -> None:
    bundle = load_bundle()
    record = _record(bundle, sample_index=4).model_copy(
        update={"output": {**_record(bundle, sample_index=4).output, "issues": []}}
    )
    sample = next(item for item in bundle.evaluation_samples if item.id == record.sample_id)
    reference = bundle.references[record.sample_id]
    annotation = _adjudicated_annotation(record, reference).model_copy(
        update={
            "issue_matches": [],
            "unmatched_generated_issue_ids": [],
            "unmatched_expected_issue_ids": [item.id for item in reference.expected_issues],
        }
    )

    row = evaluate_execution(record, sample, reference, annotation)
    strategy_summary = aggregate_rows([row])["groups"]
    strategy_summary = next(item for item in strategy_summary if item["group_type"] == "strategy")

    assert row["precision"]["value"] is None
    assert row["recall"]["value"] == 0
    assert row["f1"] == {
        "numerator": 0,
        "denominator": len(reference.expected_issues),
        "value": 0,
    }
    assert strategy_summary["f1"]["value"] == 0


def test_pending_or_incomplete_human_review_does_not_create_semantic_metrics() -> None:
    bundle = load_bundle()
    record = _record(bundle)
    sample = next(item for item in bundle.evaluation_samples if item.id == record.sample_id)
    reference = bundle.references[record.sample_id]
    annotation = EvaluationAnnotation(
        experiment_id=record.experiment_id,
        attempt_id=record.attempt_id,
        sample_id=record.sample_id,
        strategy=record.strategy,
    )

    row = evaluate_execution(record, sample, reference, annotation)
    assert row["annotation_status"] == "pending"
    assert row["precision"]["value"] is None
    assert row["acceptance_criteria_coverage"]["value"] is None
    assert row["bdd_validity"]["value"] == 1.0


def test_duplicate_human_match_is_marked_invalid_and_not_scored() -> None:
    bundle = load_bundle()
    record = _record(bundle)
    sample = next(item for item in bundle.evaluation_samples if item.id == record.sample_id)
    reference = bundle.references[record.sample_id]
    annotation = _adjudicated_annotation(record, reference).model_copy(
        update={
            "issue_matches": [
                SemanticMatch(expected_id=reference.expected_issues[0].id, generated_id="I1"),
                SemanticMatch(expected_id=reference.expected_issues[1].id, generated_id="I1"),
            ]
        }
    )

    row = evaluate_execution(record, sample, reference, annotation)
    assert row["annotation_status"] == "invalid"
    assert row["precision"]["value"] is None
    assert "one-to-one" in row["annotation_error"]


def test_adjudicated_additional_finding_is_supplementary_and_remains_strict_fp() -> None:
    bundle = load_bundle()
    record = _record(bundle)
    sample = next(item for item in bundle.evaluation_samples if item.id == record.sample_id)
    reference = bundle.references[record.sample_id]
    base = _adjudicated_annotation(record, reference).model_dump(mode="json")
    base.update(
        {
            "supplementary_review_status": "adjudicated",
            "additional_finding_reviews": [
                {
                    "generated_id": "I2",
                    "status": "semantically_valid_additional",
                    "rationale": (
                        "Conceito sustentado pela história e ausente do gabarito congelado."
                    ),
                    "evidence_quotes": [sample.story[:20]],
                }
            ],
        }
    )
    annotation = EvaluationAnnotation.model_validate(base)

    row = evaluate_execution(record, sample, reference, annotation)

    assert row["issue_fp"] == 1
    assert row["precision"] == {"numerator": 1, "denominator": 2, "value": 0.5}
    assert row["additional_finding_acceptance"] == {
        "numerator": 1,
        "denominator": 1,
        "value": 1.0,
    }


def test_supplementary_adjudication_must_classify_every_unmatched_issue() -> None:
    bundle = load_bundle()
    record = _record(bundle)
    reference = bundle.references[record.sample_id]
    payload = _adjudicated_annotation(record, reference).model_dump(mode="json")
    payload["supplementary_review_status"] = "adjudicated"

    with pytest.raises(ValidationError, match="classify every unmatched generated issue"):
        EvaluationAnnotation.model_validate(payload)


def test_fake_runs_are_excluded_and_exports_keep_metrics_na(tmp_path: Path) -> None:
    bundle = load_bundle()
    record = _record(bundle, fake=True)
    report = build_report(
        "metrics-test",
        [record],
        {sample.id: sample for sample in bundle.evaluation_samples},
        bundle.references,
        {},
    )
    json_path, csv_path, markdown_path = write_exports(report, tmp_path)
    exported = json_path.read_text(encoding="utf-8")
    markdown = markdown_path.read_text(encoding="utf-8")

    assert report["fake_execution_count"] == 1
    assert report["real_execution_count"] == 0
    assert '"value": null' in exported
    assert "N/A (0/0)" in markdown
    assert "excluídas das métricas" in markdown
    assert "sample_id" in csv_path.read_text(encoding="utf-8")


def test_report_aggregates_by_story_category_and_strategy() -> None:
    bundle = load_bundle()
    zero = _record(bundle)
    few = zero.model_copy(
        update={
            "attempt_id": "attempt-few",
            "strategy": "FEW_SHOT",
            "prompt_version": "v2-few",
        }
    )
    reference = bundle.references[zero.sample_id]
    annotations = {
        record.attempt_id: _adjudicated_annotation(record, reference) for record in (zero, few)
    }
    report = build_report(
        "metrics-test",
        [zero, few],
        {sample.id: sample for sample in bundle.evaluation_samples},
        bundle.references,
        annotations,
    )

    groups = report["aggregates"]["groups"]
    group_names = {(row["group_type"], row["group"]) for row in groups}
    assert ("strategy", "ZERO_SHOT") in group_names
    assert ("strategy", "FEW_SHOT") in group_names
    assert ("category", "problematic") in group_names
    assert ("category_strategy", "problematic / ZERO_SHOT") in group_names
    assert ("category_strategy", "problematic / FEW_SHOT") in group_names
    actual_rows = [row for row in report["rows"] if row["status"] != "not_run"]
    assert [row["attempt_id"] for row in actual_rows] == ["attempt-1", "attempt-few"]
    assert report["planned_combinations"] == 12
    assert report["not_run_combinations"] == 10


def test_assisted_pair_comparison_is_joined_and_exported(tmp_path: Path) -> None:
    bundle = load_bundle()
    zero = _record(bundle)
    few = zero.model_copy(
        update={
            "attempt_id": "attempt-few",
            "strategy": "FEW_SHOT",
            "prompt_version": "v2-few",
        }
    )
    reference = bundle.references[zero.sample_id]
    annotations = {}
    for record in (zero, few):
        payload = _adjudicated_annotation(record, reference).model_dump(mode="json")
        payload.pop("reviewer_refs")
        payload.pop("adjudicator_ref")
        payload.update(
            {
                "review_status": "single_human_ai_assisted_approved",
                "review_mode": "single_human_ai_assisted_post_collection",
                "provenance": "ai_assisted_proposal",
                "approval_set_sha256": "a" * 64,
                "reviewer_ref": "reviewer-test",
                "reviewed_on": "2026-12-07",
                "supplementary_review_status": "single_human_ai_assisted_approved",
            }
        )
        annotations[record.attempt_id] = AssistedEvaluationAnnotation.model_validate(payload)
    pair = AssistedPairAssessment(
        schema_version="b12-assisted-pair-assessment-v1.0",
        experiment_id="b10-pilot-b021-20261206",
        comparison_id="B10-P001",
        blind_response_ids=["B10-R001", "B10-R002"],
        left_attempt_id=zero.attempt_id,
        left_strategy="ZERO_SHOT",
        right_attempt_id=few.attempt_id,
        right_strategy="FEW_SHOT",
        review_status="single_human_ai_assisted_approved",
        review_mode="single_human_ai_assisted_post_collection",
        provenance="ai_assisted_proposal",
        approval_set_sha256="a" * 64,
        reviewer_ref="reviewer-test",
        reviewed_on="2026-12-07",
        issue_equivalence=True,
        criterion_equivalence=False,
        question_equivalence=True,
        risk_equivalence=True,
        overall_semantic_equivalence=False,
        observed_differences=["Diferença de teste."],
        rationale="Avaliação sintética exclusiva do teste.",
    )
    report = build_report(
        "b10-pilot-b021-20261206",
        [zero, few],
        {sample.id: sample for sample in bundle.evaluation_samples},
        bundle.references,
        annotations,
        pair_assessments=[pair],
    )

    comparison = report["semantic_pair_comparison"]
    assert comparison["comparison_count"] == 1
    assert comparison["dimension_summary"][0]["equivalent_count"] == 1
    assert comparison["dimension_summary"][-1]["equivalent_count"] == 0
    assert report["semantic_pairing"]["semantic_metrics_status"] == (
        "fully_reviewed_single_human_ai_assisted"
    )
    assert report["comparison_winners"]

    json_path, _, markdown_path = write_exports(report, tmp_path)
    assert "B10-P001" in json_path.read_text(encoding="utf-8")
    assert "| Regras |" in markdown_path.read_text(encoding="utf-8")
    assert (tmp_path / "b10-pilot-b021-20261206-semantic-metrics.svg").exists()
    assert (tmp_path / "b10-pilot-b021-20261206-operational-comparison.svg").exists()
    assert (tmp_path / "b10-pilot-b021-20261206-pair-equivalence.svg").exists()
    assert (tmp_path / "b10-pilot-b021-20261206-semantic-pairs.csv").exists()


def _b10_records(bundle) -> list[ExecutionRecord]:
    start = datetime(2026, 12, 6, tzinfo=UTC)
    offsets = [0.0]
    for index in range(1, 12):
        offsets.append(offsets[-1] + (59.740924 if index == 5 else 60.0))
    records = []
    index = 0
    for sample_index, sample in enumerate(bundle.evaluation_samples):
        for strategy in ("ZERO_SHOT", "FEW_SHOT"):
            started_at = start + timedelta(seconds=offsets[index])
            failed = sample.id == "B02-EVAL-003" and strategy == "ZERO_SHOT"
            record = _record(bundle, sample_index=sample_index).model_copy(
                update={
                    "experiment_id": "b10-pilot-b021-20261206",
                    "attempt_id": f"attempt-{index + 1:02d}",
                    "sample_id": sample.id,
                    "category": sample.category,
                    "strategy": strategy,
                    "status": "failed" if failed else "completed",
                    "provider": "gemini",
                    "model_requested": "gemini-3.5-flash-lite",
                    "model_id": "gemini-3.5-flash-lite",
                    "started_at": started_at,
                    "finished_at": started_at + timedelta(milliseconds=5241 if failed else 4000),
                    "latency_ms": 5241 if failed else 4000,
                    "input_tokens": None if failed else 100 + index,
                    "output_tokens": None if failed else 200 + index,
                    "total_tokens": None if failed else 300 + index,
                    "output": None if failed else _record(bundle, sample_index=sample_index).output,
                    "error_code": "LLM_OUTPUT_INCOMPLETE" if failed else None,
                    "is_fake": False,
                }
            )
            records.append(record)
            index += 1
    return records


def test_operational_report_audits_interval_failure_and_all_attempts(
    tmp_path: Path,
) -> None:
    bundle = load_bundle()
    records = _b10_records(bundle)
    report = build_report(
        "b10-pilot-b021-20261206",
        records,
        {sample.id: sample for sample in bundle.evaluation_samples},
        bundle.references,
        {},
        min_request_interval_seconds=60.0,
    )

    operational = report["operational"]
    assert operational["summary"]["attempt_count"] == 12
    assert operational["summary"]["completed_count"] == 11
    assert operational["summary"]["failed_count"] == 1
    assert operational["summary"]["total_tokens"]["known_attempts"] == 11
    assert operational["request_interval_audit"]["observed_interval_count"] == 11
    assert operational["request_interval_audit"]["minimum_observed_seconds"] == 59.740924
    assert operational["request_interval_audit"]["minimum_deviation_seconds"] == -0.259076
    assert operational["request_interval_audit"]["below_configured_minimum_count"] == 1
    assert operational["failure_diagnostics"][0]["error_code"] == "LLM_OUTPUT_INCOMPLETE"
    assert operational["http_status_diagnostic"]["status_503_recorded"] is False
    assert report["semantic_pairing"]["paired_story_count"] == 5
    assert report["semantic_pairing"]["paired_valid_response_count"] == 10
    assert report["semantic_pairing"]["singleton_completed_story_ids"] == ["B02-EVAL-003"]

    json_path, csv_path, markdown_path = write_exports(report, tmp_path)
    csv_rows = csv_path.read_text(encoding="utf-8").splitlines()
    markdown = markdown_path.read_text(encoding="utf-8")
    exported = json.loads(json_path.read_text(encoding="utf-8"))
    assert len(csv_rows) == 13
    assert len(exported["operational"]["request_interval_audit"]["intervals"]) == 11
    assert "59.740924 s" in markdown
    assert "0.259076 s" in markdown
    assert "HTTP 503" in markdown


def test_blind_package_has_11_pending_forms_and_five_anonymous_pairs(
    tmp_path: Path,
) -> None:
    bundle = load_bundle()
    records = _b10_records(bundle)
    package_dir = tmp_path / "blind"
    mapping_path = tmp_path / "internal" / "b10-map.json"
    result = write_blind_package(
        "b10-pilot-b021-20261206",
        records,
        {sample.id: sample for sample in bundle.evaluation_samples},
        bundle.references,
        package_dir,
        mapping_path,
    )

    packet_text = (package_dir / "packet.json").read_text(encoding="utf-8")
    packet = json.loads(packet_text)
    pairs = [json.loads(line) for line in (package_dir / "pairs.jsonl").read_text().splitlines()]
    mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
    assert result["eligible_response_count"] == 11
    assert result["complete_pair_count"] == 5
    assert len(packet["responses"]) == 11
    assert len(pairs) == 5
    assert "ZERO_SHOT" not in packet_text and "FEW_SHOT" not in packet_text
    assert all(
        "attempt_id" not in response and "strategy" not in response
        for response in packet["responses"]
    )
    assert {item["strategy"] for item in mapping["responses"]} == {
        "ZERO_SHOT",
        "FEW_SHOT",
    }
    for reviewer in ("reviewer-1", "reviewer-2"):
        forms = [
            json.loads(line)
            for line in (package_dir / "forms" / f"{reviewer}.jsonl").read_text().splitlines()
        ]
        pair_forms = [
            json.loads(line)
            for line in (package_dir / "forms" / f"{reviewer}-pairs.jsonl").read_text().splitlines()
        ]
        assert len(forms) == 11
        assert len(pair_forms) == 5
        assert all(form["review_status"] == "pending" for form in forms + pair_forms)
        assert all(form["factual_claims_reviewed"] is None for form in forms)
    with pytest.raises(FileExistsError):
        write_blind_package(
            "b10-pilot-b021-20261206",
            records,
            {sample.id: sample for sample in bundle.evaluation_samples},
            bundle.references,
            package_dir,
            mapping_path,
        )


def test_annotation_template_is_created_only_for_real_successes(tmp_path: Path) -> None:
    bundle = load_bundle()
    real = _record(bundle)
    fake = _record(bundle, fake=True).model_copy(update={"attempt_id": "attempt-fake"})
    destination = tmp_path / "reviews.jsonl"

    assert initialize_annotations("metrics-test", [real, fake], destination) == 1
    annotations = load_annotations(destination)
    assert list(annotations) == ["attempt-1"]
    assert annotations["attempt-1"].review_status == "pending"
    with pytest.raises(FileExistsError):
        initialize_annotations("metrics-test", [real], destination)


def test_b08_pydantic_schemas_are_valid_json_schema_documents() -> None:
    schemas = (
        (Path("research/evaluation/annotation.schema.json"), EvaluationAnnotation),
        (Path("research/experiments/manifest.schema.json"), ExperimentManifest),
        (Path("research/experiments/execution.schema.json"), ExecutionRecord),
    )
    for schema_path, model in schemas:
        schema = __import__("json").loads(schema_path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        assert schema == model.model_json_schema()
