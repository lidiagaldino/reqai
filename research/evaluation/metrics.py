from __future__ import annotations

from collections import defaultdict
from typing import Any

from research.dataset_validation import ReferenceAnnotation, StorySample
from research.evaluation.assisted_models import AssistedEvaluationAnnotation
from research.evaluation.models import EvaluationAnnotation
from research.experiments.models import ExecutionRecord

AnnotationInput = EvaluationAnnotation | AssistedEvaluationAnnotation


def _semantically_approved(annotation: AnnotationInput | None) -> bool:
    if annotation is None:
        return False
    return annotation.review_status in {
        "adjudicated",
        "single_human_ai_assisted_approved",
    }


def _ratio(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def _metric(numerator: int, denominator: int) -> dict[str, int | float | None]:
    return {
        "numerator": numerator,
        "denominator": denominator,
        "value": _ratio(numerator, denominator),
    }


def _f1(true_positives: int, false_positives: int, false_negatives: int) -> float | None:
    denominator = 2 * true_positives + false_positives + false_negatives
    return 2 * true_positives / denominator if denominator else None


def _bdd_valid(criteria: list[dict[str, Any]]) -> tuple[int, int]:
    valid = 0
    for item in criteria:
        given = item.get("given")
        then = item.get("then")
        if (
            isinstance(given, list)
            and bool(given)
            and all(isinstance(value, str) and value.strip() for value in given)
            and isinstance(item.get("when"), str)
            and item["when"].strip()
            and isinstance(then, list)
            and bool(then)
            and all(isinstance(value, str) and value.strip() for value in then)
        ):
            valid += 1
    return valid, len(criteria)


def _validate_annotation_complete(
    annotation: AnnotationInput,
    record: ExecutionRecord,
    sample: StorySample,
    reference: ReferenceAnnotation,
) -> None:
    if (
        annotation.experiment_id != record.experiment_id
        or annotation.attempt_id != record.attempt_id
        or annotation.sample_id != record.sample_id
        or annotation.strategy != record.strategy
    ):
        raise ValueError("Human evaluation does not identify the selected execution.")

    output = record.output or {}
    generated_issue_ids = {item["id"] for item in output.get("issues", [])}
    expected_issue_ids = {item.id for item in reference.expected_issues}
    allowed_evidence = [sample.title, sample.story, sample.context]
    allowed_evidence.extend(rule.text for rule in sample.confirmed_rules)
    for additional in annotation.additional_finding_reviews:
        if additional.generated_id not in annotation.unmatched_generated_issue_ids:
            raise ValueError(
                "Supplementary findings must remain unmatched in the strict gold review."
            )
        if any(
            not any(quote in source for source in allowed_evidence)
            for quote in additional.evidence_quotes
        ):
            raise ValueError("Supplementary finding evidence must be a literal input substring.")
    issue_generated_matches = [match.generated_id for match in annotation.issue_matches]
    issue_expected_matches = [match.expected_id for match in annotation.issue_matches]
    if len(annotation.unmatched_generated_issue_ids) != len(
        set(annotation.unmatched_generated_issue_ids)
    ) or len(annotation.unmatched_expected_issue_ids) != len(
        set(annotation.unmatched_expected_issue_ids)
    ):
        raise ValueError("Unmatched issue decisions cannot contain duplicates.")
    if len(issue_generated_matches) != len(set(issue_generated_matches)) or len(
        issue_expected_matches
    ) != len(set(issue_expected_matches)):
        raise ValueError("Issue equivalence matches must be one-to-one.")
    if set(issue_generated_matches) & set(annotation.unmatched_generated_issue_ids):
        raise ValueError("A generated issue cannot be both matched and unmatched.")
    if set(issue_expected_matches) & set(annotation.unmatched_expected_issue_ids):
        raise ValueError("A reference issue cannot be both matched and unmatched.")
    if (
        set(issue_generated_matches) | set(annotation.unmatched_generated_issue_ids)
        != generated_issue_ids
    ):
        raise ValueError("Human evaluation must classify every generated issue exactly once.")
    if (
        set(issue_expected_matches) | set(annotation.unmatched_expected_issue_ids)
        != expected_issue_ids
    ):
        raise ValueError("Human evaluation must classify every reference issue exactly once.")

    generated_criterion_ids = {item["id"] for item in output.get("criteria", [])}
    expected_criterion_ids = {item.id for item in reference.expected_criteria}
    criterion_generated_matches = [match.generated_id for match in annotation.criterion_matches]
    criterion_expected_matches = [match.expected_id for match in annotation.criterion_matches]
    if len(annotation.unmatched_generated_criterion_ids) != len(
        set(annotation.unmatched_generated_criterion_ids)
    ) or len(annotation.unmatched_expected_criterion_ids) != len(
        set(annotation.unmatched_expected_criterion_ids)
    ):
        raise ValueError("Unmatched criterion decisions cannot contain duplicates.")
    if len(criterion_generated_matches) != len(set(criterion_generated_matches)) or len(
        criterion_expected_matches
    ) != len(set(criterion_expected_matches)):
        raise ValueError("Criterion equivalence matches must be one-to-one.")
    if set(criterion_generated_matches) & set(annotation.unmatched_generated_criterion_ids):
        raise ValueError("A generated criterion cannot be both matched and unmatched.")
    if set(criterion_expected_matches) & set(annotation.unmatched_expected_criterion_ids):
        raise ValueError("A reference criterion cannot be both matched and unmatched.")
    if (
        set(criterion_generated_matches) | set(annotation.unmatched_generated_criterion_ids)
        != generated_criterion_ids
    ):
        raise ValueError("Human evaluation must classify every generated criterion exactly once.")
    if (
        set(criterion_expected_matches) | set(annotation.unmatched_expected_criterion_ids)
        != expected_criterion_ids
    ):
        raise ValueError("Human evaluation must classify every reference criterion exactly once.")

    rules = {item.id for item in reference.expected_rules}
    covered_rule_ids = [decision.expected_rule_id for decision in annotation.rule_coverage]
    if len(covered_rule_ids) != len(set(covered_rule_ids)) or set(covered_rule_ids) != rules:
        raise ValueError(
            "Human evaluation must decide coverage for every reference rule exactly once."
        )
    if any(
        generated_id not in generated_criterion_ids
        for decision in annotation.rule_coverage
        for generated_id in decision.covered_by_generated_criteria
    ):
        raise ValueError("Rule coverage refers to an unknown generated criterion.")
    if any(
        len(decision.covered_by_generated_criteria)
        != len(set(decision.covered_by_generated_criteria))
        for decision in annotation.rule_coverage
    ):
        raise ValueError("Rule coverage criterion references cannot contain duplicates.")

    support_ids = [decision.generated_id for decision in annotation.criterion_support]
    if len(support_ids) != len(set(support_ids)) or set(support_ids) != generated_criterion_ids:
        raise ValueError("Human evaluation must assess every generated criterion exactly once.")

    if isinstance(annotation, AssistedEvaluationAnnotation):
        if (
            annotation.review_status != "single_human_ai_assisted_approved"
            or annotation.review_mode != "single_human_ai_assisted_post_collection"
            or annotation.provenance != "ai_assisted_proposal"
        ):
            raise ValueError("Assisted metrics require an explicitly approved single-reviewer record.")
    elif annotation.review_status != "adjudicated":
        raise ValueError("Legacy semantic metrics require an adjudicated human evaluation.")


def evaluate_execution(
    record: ExecutionRecord,
    sample: StorySample,
    reference: ReferenceAnnotation,
    annotation: AnnotationInput | None,
) -> dict[str, Any]:
    """Calculate structural metrics and only explicitly approved semantic metrics."""
    base: dict[str, Any] = {
        "experiment_id": record.experiment_id,
        "attempt_id": record.attempt_id,
        "sample_id": record.sample_id,
        "category": sample.category,
        "strategy": record.strategy,
        "status": record.status,
        "is_fake": record.is_fake,
        "annotation_status": annotation.review_status if annotation else "missing",
        "review_mode": getattr(annotation, "review_mode", None) if annotation else None,
        "provenance": getattr(annotation, "provenance", None) if annotation else None,
        "approval_set_sha256": getattr(annotation, "approval_set_sha256", None)
        if annotation
        else None,
        "reviewer_ref": getattr(annotation, "reviewer_ref", None) if annotation else None,
        "reviewed_on": (
            annotation.reviewed_on.isoformat()
            if isinstance(annotation, AssistedEvaluationAnnotation)
            else None
        ),
        "supplementary_review_status": (
            getattr(annotation, "supplementary_review_status", "not_assessed")
            if annotation
            else "missing"
        ),
        "additional_finding_acceptance": _metric(0, 0),
        "model_requested": record.model_requested,
        "model_id": record.model_id,
        "prompt_version": record.prompt_version,
        "prompt_sha256": record.prompt_sha256,
        "generation_config": record.generation_config,
        "latency_ms": record.latency_ms,
        "input_tokens": record.input_tokens,
        "output_tokens": record.output_tokens,
        "total_tokens": record.total_tokens,
        "error_code": record.error_code,
        "generated_output": record.output,
    }
    if record.is_fake or record.status != "completed" or record.output is None:
        base.update(
            {
                "issue_tp": None,
                "issue_fp": None,
                "issue_fn": None,
                "precision": _metric(0, 0),
                "recall": _metric(0, 0),
                "f1": _metric(0, 0),
                "acceptance_criteria_coverage": _metric(0, 0),
                "reference_rule_coverage": _metric(0, 0),
                "criterion_support_rate": _metric(0, 0),
                "bdd_validity": _metric(0, 0),
                "hallucination_rate": _metric(0, 0),
            }
        )
        return base

    output = record.output
    valid_bdd, total_bdd = _bdd_valid(output.get("criteria", []))
    base["bdd_validity"] = _metric(valid_bdd, total_bdd)
    base["precision"] = _metric(0, 0)
    base["recall"] = _metric(0, 0)
    base["f1"] = _metric(0, 0)
    base["acceptance_criteria_coverage"] = _metric(0, 0)
    base["reference_rule_coverage"] = _metric(0, 0)
    base["criterion_support_rate"] = _metric(0, 0)
    base["hallucination_rate"] = _metric(0, 0)
    if not _semantically_approved(annotation):
        return base

    try:
        _validate_annotation_complete(annotation, record, sample, reference)
    except (ValueError, KeyError, TypeError) as error:
        base["annotation_status"] = "invalid"
        base["annotation_error"] = str(error)
        return base

    true_positives = len(annotation.issue_matches)
    false_positives = len(annotation.unmatched_generated_issue_ids)
    false_negatives = len(annotation.unmatched_expected_issue_ids)
    base.update(
        {
            "issue_tp": true_positives,
            "issue_fp": false_positives,
            "issue_fn": false_negatives,
            "precision": _metric(true_positives, true_positives + false_positives),
            "recall": _metric(true_positives, true_positives + false_negatives),
            "f1": {
                "numerator": 2 * true_positives,
                "denominator": 2 * true_positives + false_positives + false_negatives,
                "value": _f1(true_positives, false_positives, false_negatives),
            },
            "acceptance_criteria_coverage": _metric(
                len(annotation.criterion_matches), len(reference.expected_criteria)
            ),
            "reference_rule_coverage": _metric(
                sum(decision.covered for decision in annotation.rule_coverage),
                len(reference.expected_rules),
            ),
            "criterion_support_rate": _metric(
                sum(
                    decision.supported_or_labeled_as_hypothesis
                    for decision in annotation.criterion_support
                ),
                len(annotation.criterion_support),
            ),
            "hallucination_rate": _metric(
                annotation.unsupported_factual_claims or 0,
                annotation.factual_claims_reviewed or 0,
            ),
        }
    )
    supplementary_approved = (
        isinstance(annotation, EvaluationAnnotation)
        and annotation.supplementary_review_status == "adjudicated"
    ) or (
        isinstance(annotation, AssistedEvaluationAnnotation)
        and annotation.supplementary_review_status == "single_human_ai_assisted_approved"
    )
    if supplementary_approved:
        accepted_additional = sum(
            item.status == "semantically_valid_additional"
            for item in annotation.additional_finding_reviews
        )
        base["additional_finding_acceptance"] = _metric(
            accepted_additional,
            len(annotation.additional_finding_reviews),
        )
    return base


def _sum_metric(rows: list[dict[str, Any]], key: str) -> dict[str, int | float | None]:
    numerator = denominator = 0
    for row in rows:
        metric = row.get(key) or {}
        if metric.get("value") is None:
            continue
        numerator += int(metric["numerator"])
        denominator += int(metric["denominator"])
    return _metric(numerator, denominator)


def aggregate_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Create micro-aggregates by prompt strategy and by evaluation category."""
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[("strategy", row["strategy"])].append(row)
        groups[("category", row["category"])].append(row)
        groups[("category_strategy", f"{row['category']} / {row['strategy']}")].append(row)
    summary = []
    for (group_type, group_name), members in sorted(groups.items()):
        issue_rows = [row for row in members if row.get("issue_tp") is not None]
        tp = sum(row["issue_tp"] for row in issue_rows)
        fp = sum(row["issue_fp"] for row in issue_rows)
        fn = sum(row["issue_fn"] for row in issue_rows)
        summary.append(
            {
                "group_type": group_type,
                "group": group_name,
                "execution_count": len(members),
                "semantically_reviewed_count": len(issue_rows),
                "assisted_review_count": sum(
                    row.get("annotation_status") == "single_human_ai_assisted_approved"
                    for row in members
                ),
                "issue_tp": tp if issue_rows else None,
                "issue_fp": fp if issue_rows else None,
                "issue_fn": fn if issue_rows else None,
                "precision": _metric(tp, tp + fp) if issue_rows else _metric(0, 0),
                "recall": _metric(tp, tp + fn) if issue_rows else _metric(0, 0),
                "f1": {
                    "numerator": 2 * tp,
                    "denominator": 2 * tp + fp + fn,
                    "value": _f1(tp, fp, fn) if issue_rows else None,
                },
                "acceptance_criteria_coverage": _sum_metric(
                    members, "acceptance_criteria_coverage"
                ),
                "reference_rule_coverage": _sum_metric(members, "reference_rule_coverage"),
                "criterion_support_rate": _sum_metric(members, "criterion_support_rate"),
                "bdd_validity": _sum_metric(members, "bdd_validity"),
                "hallucination_rate": _sum_metric(members, "hallucination_rate"),
                "additional_finding_acceptance": _sum_metric(
                    members, "additional_finding_acceptance"
                ),
            }
        )
    return {"groups": summary}


def calculate_report(
    records: list[ExecutionRecord],
    samples: dict[str, StorySample],
    references: dict[str, ReferenceAnnotation],
    annotations: dict[str, AnnotationInput],
) -> dict[str, Any]:
    rows = []
    for record in records:
        annotation = annotations.get(record.attempt_id)
        rows.append(
            evaluate_execution(
                record, samples[record.sample_id], references[record.sample_id], annotation
            )
        )
    return {
        "experiment_id": records[0].experiment_id if records else None,
        "real_execution_count": sum(not record.is_fake for record in records),
        "fake_execution_count": sum(record.is_fake for record in records),
        "completed_real_count": sum(
            not record.is_fake and record.status == "completed" for record in records
        ),
        "failed_real_count": sum(
            not record.is_fake and record.status == "failed" for record in records
        ),
        "started_real_count": sum(
            not record.is_fake and record.status == "started" for record in records
        ),
        "adjudicated_count": sum(row["annotation_status"] == "adjudicated" for row in rows),
        "assisted_review_count": sum(
            row["annotation_status"] == "single_human_ai_assisted_approved" for row in rows
        ),
        "semantically_reviewed_count": sum(
            row["annotation_status"]
            in {"adjudicated", "single_human_ai_assisted_approved"}
            for row in rows
        ),
        "rows": rows,
        "executions": [record.model_dump(mode="json") for record in records],
        "aggregates": aggregate_rows(rows),
        "note": (
            "Resultados fake são excluídos das métricas de desempenho. Métricas sem execuções "
            "reais ou revisão humana aprovada por um dos modos registrados são N/A."
        ),
    }
