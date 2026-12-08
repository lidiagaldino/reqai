from __future__ import annotations

import csv
import html
import json
import os
import statistics
from collections import defaultdict
from itertools import pairwise
from pathlib import Path
from typing import Any

from research.dataset_validation import ReferenceAnnotation, StorySample
from research.evaluation.assisted_models import (
    AssistedEvaluationAnnotation,
    AssistedPairAssessment,
)
from research.evaluation.metrics import aggregate_rows, calculate_report
from research.evaluation.models import EvaluationAnnotation
from research.experiments.models import ExecutionRecord

AnnotationInput = EvaluationAnnotation | AssistedEvaluationAnnotation

PAIR_DIMENSIONS = (
    "issue_equivalence",
    "criterion_equivalence",
    "question_equivalence",
    "risk_equivalence",
    "overall_semantic_equivalence",
)


def _metric(numerator: int, denominator: int) -> dict[str, int | float | None]:
    return {
        "numerator": numerator,
        "denominator": denominator,
        "value": numerator / denominator if denominator else None,
    }


def _atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(content, encoding="utf-8")
    os.replace(temporary, path)


def initialize_annotations(
    experiment_id: str,
    records: list[ExecutionRecord],
    destination: Path,
) -> int:
    eligible = [record for record in records if not record.is_fake and record.status == "completed"]
    if destination.exists():
        raise FileExistsError(f"Refusing to overwrite human annotations: {destination}")
    rows = []
    for record in eligible:
        rows.append(
            EvaluationAnnotation(
                experiment_id=experiment_id,
                attempt_id=record.attempt_id,
                sample_id=record.sample_id,
                strategy=record.strategy,
            ).model_dump(mode="json")
        )
    _atomic_write(
        destination,
        "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows),
    )
    return len(rows)


def load_annotations(path: Path) -> dict[str, AnnotationInput]:
    if not path.exists():
        return {}
    annotations: dict[str, AnnotationInput] = {}
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        payload = json.loads(line)
        annotation_model = (
            AssistedEvaluationAnnotation
            if payload.get("review_status") == "single_human_ai_assisted_approved"
            else EvaluationAnnotation
        )
        annotation = annotation_model.model_validate(payload)
        if annotation.attempt_id in annotations:
            raise ValueError(
                f"Duplicate annotation for attempt {annotation.attempt_id} at line {line_number}."
            )
        annotations[annotation.attempt_id] = annotation
    return annotations


def load_pair_assessments(path: Path) -> list[AssistedPairAssessment]:
    if not path.exists():
        return []
    assessments = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            assessments.append(AssistedPairAssessment.model_validate_json(line))
        except ValueError as error:
            raise ValueError(f"Invalid pair assessment at line {line_number}: {error}") from error
    return assessments


def build_report(
    experiment_id: str,
    records: list[ExecutionRecord],
    samples: dict[str, StorySample],
    references: dict[str, ReferenceAnnotation],
    annotations: dict[str, AnnotationInput],
    min_request_interval_seconds: float | None = None,
    pair_assessments: list[AssistedPairAssessment] | None = None,
) -> dict[str, Any]:
    grouped: dict[tuple[str, str], list[ExecutionRecord]] = {}
    for record in records:
        grouped.setdefault((record.sample_id, record.strategy), []).append(record)

    selected: list[ExecutionRecord] = []
    for sample in samples.values():
        for strategy in ("ZERO_SHOT", "FEW_SHOT"):
            attempts = grouped.get((sample.id, strategy), [])
            if not attempts:
                continue
            semantically_approved = [
                record
                for record in attempts
                if record.status == "completed"
                and annotations.get(record.attempt_id) is not None
                and annotations[record.attempt_id].review_status
                in {"adjudicated", "single_human_ai_assisted_approved"}
            ]
            completed = [record for record in attempts if record.status == "completed"]
            selected.append((semantically_approved or completed or attempts)[-1])

    report = calculate_report(selected, samples, references, annotations)
    report["experiment_id"] = experiment_id
    rows_by_key = {(row["sample_id"], row["strategy"]): row for row in report["rows"]}
    rows = []
    for sample in samples.values():
        for strategy in ("ZERO_SHOT", "FEW_SHOT"):
            row = rows_by_key.get((sample.id, strategy))
            if row is None:
                row = {
                    "experiment_id": experiment_id,
                    "attempt_id": None,
                    "sample_id": sample.id,
                    "category": sample.category,
                    "strategy": strategy,
                    "status": "not_run",
                    "is_fake": False,
                    "annotation_status": "missing",
                    "supplementary_review_status": "missing",
                    "review_mode": None,
                    "provenance": None,
                    "approval_set_sha256": None,
                    "reviewer_ref": None,
                    "reviewed_on": None,
                    "model_requested": None,
                    "model_id": None,
                    "prompt_version": None,
                    "prompt_sha256": None,
                    "generation_config": None,
                    "latency_ms": None,
                    "input_tokens": None,
                    "output_tokens": None,
                    "total_tokens": None,
                    "error_code": None,
                    "generated_output": None,
                    "issue_tp": None,
                    "issue_fp": None,
                    "issue_fn": None,
                    "precision": {"numerator": 0, "denominator": 0, "value": None},
                    "recall": {"numerator": 0, "denominator": 0, "value": None},
                    "f1": {"numerator": 0, "denominator": 0, "value": None},
                    "acceptance_criteria_coverage": {
                        "numerator": 0,
                        "denominator": 0,
                        "value": None,
                    },
                    "reference_rule_coverage": {
                        "numerator": 0,
                        "denominator": 0,
                        "value": None,
                    },
                    "criterion_support_rate": {
                        "numerator": 0,
                        "denominator": 0,
                        "value": None,
                    },
                    "bdd_validity": {"numerator": 0, "denominator": 0, "value": None},
                    "hallucination_rate": {
                        "numerator": 0,
                        "denominator": 0,
                        "value": None,
                    },
                    "additional_finding_acceptance": {
                        "numerator": 0,
                        "denominator": 0,
                        "value": None,
                    },
                }
            rows.append(row)
    report["rows"] = rows
    # Include all planned combinations, including N/A rows that have not run.
    report["aggregates"] = aggregate_rows(rows)
    report["executions"] = [record.model_dump(mode="json") for record in records]
    report["real_execution_count"] = sum(not record.is_fake for record in records)
    report["fake_execution_count"] = sum(record.is_fake for record in records)
    report["completed_real_count"] = sum(
        not record.is_fake and record.status == "completed" for record in records
    )
    report["failed_real_count"] = sum(
        not record.is_fake and record.status == "failed" for record in records
    )
    report["started_real_count"] = sum(
        not record.is_fake and record.status == "started" for record in records
    )
    report["planned_combinations"] = len(samples) * 2
    report["not_run_combinations"] = sum(row["status"] == "not_run" for row in rows)
    report["adjudicated_count"] = sum(row["annotation_status"] == "adjudicated" for row in rows)
    report["assisted_review_count"] = sum(
        row["annotation_status"] == "single_human_ai_assisted_approved" for row in rows
    )
    report["semantically_reviewed_count"] = report["adjudicated_count"] + report["assisted_review_count"]
    real_records = [record for record in records if not record.is_fake]
    interval_audit = _request_interval_audit(real_records, min_request_interval_seconds)
    interval_by_attempt = {
        item["to_attempt_id"]: item["interval_seconds"] for item in interval_audit["intervals"]
    }
    attempts_by_id = {record.attempt_id: record for record in records}
    for row in rows:
        record = attempts_by_id.get(row["attempt_id"])
        row["started_at"] = record.started_at.isoformat() if record else None
        row["finished_at"] = record.finished_at.isoformat() if record else None
        row["interval_since_previous_start_seconds"] = interval_by_attempt.get(row["attempt_id"])
    report["operational"] = {
        "scope": "real_attempts_only",
        "summary": _operational_summary(real_records),
        "aggregates": _operational_aggregates(real_records),
        "request_interval_audit": interval_audit,
        "failure_diagnostics": _failure_diagnostics(real_records),
        "http_status_diagnostic": {
            "status_503_recorded": False,
            "http_status_field_persisted": False,
            "interpretation": (
                "O schema das execuções B10 guarda códigos de erro sanitizados, mas não guarda "
                "status HTTP. O artefato deste experimento não permite confirmar "
                "uma ocorrência 503."
            ),
        },
    }
    pairing = _paired_semantic_eligibility(real_records)
    completed_attempt_ids = {
        record.attempt_id
        for record in real_records
        if record.status == "completed" and record.output is not None
    }
    reviewed_attempt_ids = {
        attempt_id
        for attempt_id in completed_attempt_ids
        if annotations.get(attempt_id) is not None
        and annotations[attempt_id].review_status
        in {"adjudicated", "single_human_ai_assisted_approved"}
    }
    pairing["semantic_metrics_computed"] = bool(reviewed_attempt_ids)
    pairing["semantic_reviewed_response_count"] = len(reviewed_attempt_ids)
    pairing["semantic_metrics_status"] = (
        "fully_reviewed_single_human_ai_assisted"
        if completed_attempt_ids
        and reviewed_attempt_ids == completed_attempt_ids
        and all(
            isinstance(annotations[attempt_id], AssistedEvaluationAnnotation)
            for attempt_id in reviewed_attempt_ids
        )
        else "partially_reviewed"
        if reviewed_attempt_ids
        else "pending_human_review"
    )
    report["semantic_pairing"] = pairing
    report["semantic_pair_comparison"] = _semantic_pair_comparison(
        pair_assessments or [], rows
    )
    report["comparison_winners"] = _comparison_winners(report)
    return report


def _semantic_pair_comparison(
    assessments: list[AssistedPairAssessment], rows: list[dict[str, Any]]
) -> dict[str, Any]:
    row_by_attempt = {
        row["attempt_id"]: row for row in rows if row.get("attempt_id") is not None
    }
    comparisons = []
    seen_ids: set[str] = set()
    for assessment in assessments:
        if assessment.comparison_id in seen_ids:
            raise ValueError(f"duplicate semantic pair assessment: {assessment.comparison_id}")
        seen_ids.add(assessment.comparison_id)
        if (
            assessment.review_status != "single_human_ai_assisted_approved"
            or assessment.review_mode != "single_human_ai_assisted_post_collection"
            or assessment.provenance != "ai_assisted_proposal"
        ):
            raise ValueError(f"{assessment.comparison_id}: pair review is not approved with provenance")
        left = row_by_attempt.get(assessment.left_attempt_id)
        right = row_by_attempt.get(assessment.right_attempt_id)
        if left is None or right is None:
            raise ValueError(f"{assessment.comparison_id}: pair attempt is absent from the report")
        if (
            left["status"] != "completed"
            or right["status"] != "completed"
            or left["sample_id"] != right["sample_id"]
            or left["strategy"] != assessment.left_strategy
            or right["strategy"] != assessment.right_strategy
        ):
            raise ValueError(f"{assessment.comparison_id}: pair mapping disagrees with report rows")
        approval_hashes = {left.get("approval_set_sha256"), right.get("approval_set_sha256")}
        if approval_hashes != {assessment.approval_set_sha256}:
            raise ValueError(f"{assessment.comparison_id}: approval hash differs across paired rows")
        comparisons.append(
            {
                "comparison_id": assessment.comparison_id,
                "sample_id": left["sample_id"],
                "category": left["category"],
                "blind_response_ids": assessment.blind_response_ids,
                "left_attempt_id": assessment.left_attempt_id,
                "left_strategy": assessment.left_strategy,
                "right_attempt_id": assessment.right_attempt_id,
                "right_strategy": assessment.right_strategy,
                **{dimension: getattr(assessment, dimension) for dimension in PAIR_DIMENSIONS},
                "observed_differences": assessment.observed_differences,
                "provenance": assessment.provenance,
                "review_mode": assessment.review_mode,
                "approval_set_sha256": assessment.approval_set_sha256,
                "reviewer_ref": assessment.reviewer_ref,
                "reviewed_on": assessment.reviewed_on.isoformat(),
            }
        )
    summaries = [
        {
            "dimension": dimension,
            "equivalent_count": sum(bool(row[dimension]) for row in comparisons),
            "assessed_count": len(comparisons),
            "equivalence_rate": (
                sum(bool(row[dimension]) for row in comparisons) / len(comparisons)
                if comparisons
                else None
            ),
        }
        for dimension in PAIR_DIMENSIONS
    ]
    return {
        "status": (
            "single_human_ai_assisted_approved" if comparisons else "not_provided"
        ),
        "provenance": "ai_assisted_proposal" if comparisons else None,
        "comparison_count": len(comparisons),
        "comparisons": comparisons,
        "dimension_summary": summaries,
        "interpretation": (
            "Equivalência mede semelhança entre respostas, não superioridade de uma estratégia."
        ),
    }


def _comparison_winners(report: dict[str, Any]) -> list[dict[str, Any]]:
    groups = report["aggregates"]["groups"]
    semantic_rows = {
        row["group"]: row
        for row in groups
        if row["group_type"] == "strategy"
    }
    operations = {
        row["group"]: row
        for row in report["operational"]["aggregates"]
        if row["group_type"] == "strategy"
    }
    candidates: list[tuple[str, str, str, dict[str, Any], dict[str, Any]]] = []
    for metric in (
        "precision",
        "recall",
        "f1",
        "acceptance_criteria_coverage",
        "reference_rule_coverage",
        "criterion_support_rate",
        "hallucination_rate",
        "bdd_validity",
    ):
        candidates.append((metric, "semantic", "lower" if metric == "hallucination_rate" else "higher", semantic_rows, {}))
    candidates.extend(
        [
            ("completion_rate", "operational", "higher", {}, operations),
            ("mean_latency_ms", "operational", "lower", {}, operations),
            ("mean_known_total_tokens", "operational", "lower", {}, operations),
        ]
    )
    results = []
    for dimension, scope, direction, semantic, operational in candidates:
        values: dict[str, dict[str, Any]] = {}
        for strategy in ("ZERO_SHOT", "FEW_SHOT"):
            if scope == "semantic":
                metric_value = semantic.get(strategy, {}).get(dimension, {})
                values[strategy] = {
                    "value": metric_value.get("value"),
                    "numerator": metric_value.get("numerator"),
                    "denominator": metric_value.get("denominator"),
                }
            else:
                operation = operational.get(strategy, {})
                if dimension == "completion_rate":
                    metric_value = operation.get("completion_rate", {})
                    values[strategy] = {
                        "value": metric_value.get("value"),
                        "numerator": metric_value.get("numerator"),
                        "denominator": metric_value.get("denominator"),
                    }
                elif dimension == "mean_latency_ms":
                    latency = operation.get("latency_ms", {})
                    values[strategy] = {
                        "value": latency.get("mean"),
                        "numerator": latency.get("known_attempts"),
                        "denominator": latency.get("known_attempts"),
                    }
                else:
                    tokens = operation.get("total_tokens", {})
                    count = tokens.get("known_attempts", 0)
                    values[strategy] = {
                            "value": tokens.get("total_known_tokens", 0) / count if count else None,
                            "numerator": tokens.get("total_known_tokens", 0),
                        "denominator": count,
                    }
        zero = values["ZERO_SHOT"]["value"]
        few = values["FEW_SHOT"]["value"]
        if zero is None or few is None:
            result = "insufficient_data"
        elif abs(zero - few) <= 1e-12:
            result = "tie"
        elif (few > zero) == (direction == "higher"):
            result = "FEW_SHOT"
        else:
            result = "ZERO_SHOT"
        results.append(
            {
                "dimension": dimension,
                "scope": scope,
                "preferred_direction": direction,
                "by_strategy": values,
                "observed_leader": result,
            }
        )
    return results


def _format_metric(metric: dict[str, Any]) -> str:
    value = metric.get("value")
    numerator = metric.get("numerator", 0)
    denominator = metric.get("denominator", 0)
    if value is None:
        return f"N/A ({numerator}/{denominator})"
    return f"{value:.3f} ({numerator}/{denominator})"


def _operational_summary(records: list[ExecutionRecord]) -> dict[str, Any]:
    completed = sum(
        record.status == "completed" and record.output is not None for record in records
    )
    failed = sum(record.status == "failed" for record in records)
    started = sum(record.status == "started" for record in records)
    latencies = [record.latency_ms for record in records if record.latency_ms is not None]

    def token_summary(field: str) -> dict[str, int]:
        values = [getattr(record, field) for record in records]
        known = [value for value in values if value is not None]
        return {
            "known_attempts": len(known),
            "unknown_attempts": len(values) - len(known),
            "total_known_tokens": sum(known),
        }

    return {
        "attempt_count": len(records),
        "completed_count": completed,
        "failed_count": failed,
        "started_count": started,
        "completion_rate": _metric(completed, len(records)),
        "failure_rate": _metric(failed, len(records)),
        "latency_ms": {
            "known_attempts": len(latencies),
            "total": sum(latencies),
            "mean": statistics.mean(latencies) if latencies else None,
            "median": statistics.median(latencies) if latencies else None,
            "min": min(latencies) if latencies else None,
            "max": max(latencies) if latencies else None,
        },
        "input_tokens": token_summary("input_tokens"),
        "output_tokens": token_summary("output_tokens"),
        "total_tokens": token_summary("total_tokens"),
    }


def _operational_aggregates(records: list[ExecutionRecord]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str], list[ExecutionRecord]] = defaultdict(list)
    for record in records:
        groups[("story_strategy", f"{record.sample_id} / {record.strategy}")].append(record)
        groups[("category", record.category)].append(record)
        groups[("strategy", record.strategy)].append(record)
        groups[("category_strategy", f"{record.category} / {record.strategy}")].append(record)
    return [
        {"group_type": group_type, "group": group_name, **_operational_summary(members)}
        for (group_type, group_name), members in sorted(groups.items())
    ]


def _request_interval_audit(
    records: list[ExecutionRecord], configured_minimum: float | None
) -> dict[str, Any]:
    ordered = sorted(records, key=lambda record: (record.started_at, record.attempt_id))
    intervals = []
    for previous, current in pairwise(ordered):
        seconds = (current.started_at - previous.started_at).total_seconds()
        intervals.append(
            {
                "from_attempt_id": previous.attempt_id,
                "to_attempt_id": current.attempt_id,
                "from_started_at": previous.started_at.isoformat(),
                "to_started_at": current.started_at.isoformat(),
                "interval_seconds": seconds,
                "below_configured_minimum": (
                    seconds < configured_minimum if configured_minimum is not None else None
                ),
            }
        )
    values = [item["interval_seconds"] for item in intervals]
    minimum = min(values) if values else None
    return {
        "timestamp_source": "ExecutionRecord.started_at (UTC wall-clock timestamps)",
        "provider_invocation_monotonic_time_persisted": False,
        "configured_minimum_seconds": configured_minimum,
        "observed_interval_count": len(intervals),
        "minimum_observed_seconds": minimum,
        "minimum_deviation_seconds": (
            round(minimum - configured_minimum, 6)
            if minimum is not None and configured_minimum is not None
            else None
        ),
        "below_configured_minimum_count": sum(
            item["below_configured_minimum"] is True for item in intervals
        ),
        "interpretation": (
            "O mínimo observado é uma diferença entre timestamps UTC persistidos. Não é possível "
            "reconstruir o intervalo exato da invocação do provider porque os registros originais "
            "não guardam o instante monotônico de início da requisição."
        ),
        "intervals": intervals,
    }


def _paired_semantic_eligibility(records: list[ExecutionRecord]) -> dict[str, Any]:
    by_sample: dict[str, dict[str, ExecutionRecord]] = defaultdict(dict)
    for record in records:
        current = by_sample[record.sample_id].get(record.strategy)
        if current is None or (record.finished_at or record.started_at) >= (
            current.finished_at or current.started_at
        ):
            by_sample[record.sample_id][record.strategy] = record

    paired = []
    singleton_completed = []
    for sample_id, strategies in sorted(by_sample.items()):
        valid = {
            strategy: record
            for strategy, record in strategies.items()
            if record.status == "completed" and record.output is not None and not record.is_fake
        }
        if len(valid) == 2:
            paired.append(
                {
                    "sample_id": sample_id,
                    "zero_shot_attempt_id": valid["ZERO_SHOT"].attempt_id,
                    "few_shot_attempt_id": valid["FEW_SHOT"].attempt_id,
                }
            )
        elif len(valid) == 1:
            singleton_completed.append(sample_id)
    return {
        "semantic_metrics_computed": False,
        "semantic_metrics_status": "pending_human_review",
        "paired_story_count": len(paired),
        "paired_valid_response_count": 2 * len(paired),
        "paired_stories": paired,
        "singleton_completed_story_ids": singleton_completed,
    }


def _failure_diagnostics(records: list[ExecutionRecord]) -> list[dict[str, Any]]:
    diagnostics = []
    for record in records:
        if record.status != "failed":
            continue
        incomplete = record.error_code == "LLM_OUTPUT_INCOMPLETE"
        diagnostics.append(
            {
                "attempt_id": record.attempt_id,
                "sample_id": record.sample_id,
                "strategy": record.strategy,
                "error_code": record.error_code,
                "http_status": None,
                "latency_ms": record.latency_ms,
                "input_tokens": record.input_tokens,
                "output_tokens": record.output_tokens,
                "total_tokens": record.total_tokens,
                "provider_finish_reason": None,
                "configured_max_output_tokens": record.generation_config.get("max_output_tokens"),
                "interpretation": (
                    "O adaptador mapeia o status da interação do provider 'incomplete' para este "
                    "código. O finish_reason, o status HTTP e o uso de tokens do provider não "
                    "foram persistidos; a causa específica não pode ser determinada."
                    if incomplete
                    else "A tentativa falhou; o artefato contém somente o código sanitizado e os "
                    "metadados operacionais disponíveis."
                ),
            }
        )
    return diagnostics


def _render_operational_section(report: dict[str, Any]) -> list[str]:
    operational = report["operational"]
    summary = operational["summary"]
    latency = summary["latency_ms"]
    lines = [
        "",
        "## Comparação operacional das tentativas",
        "",
        (
            f"- Tentativas reais: {summary['attempt_count']}; "
            f"concluídas: {summary['completed_count']}; falhas: {summary['failed_count']}; "
            f"ainda iniciadas: {summary['started_count']}."
        ),
        (
            f"- Taxa de conclusão: {_format_metric(summary['completion_rate'])}; "
            f"taxa de falha: {_format_metric(summary['failure_rate'])}."
        ),
        (
            f"- Latência (ms, n={latency['known_attempts']}): média {latency['mean']}, "
            f"mediana {latency['median']}, mínimo {latency['min']}, máximo {latency['max']}."
        ),
        (
            f"- Tokens totais conhecidos: {summary['total_tokens']['total_known_tokens']} "
            f"em {summary['total_tokens']['known_attempts']} tentativas; "
            f"desconhecidos: {summary['total_tokens']['unknown_attempts']}."
        ),
        (
            f"- Preparação semântica: {report['semantic_pairing']['paired_story_count']} "
            f"pares completos ({report['semantic_pairing']['paired_valid_response_count']} "
            f"respostas); {report['semantic_pairing']['semantic_reviewed_response_count']} respostas "
            f"com revisão semântica ({report['semantic_pairing']['semantic_metrics_status']})."
        ),
        "",
        "### Operação por estratégia",
        "",
        (
            "| Estratégia | Tentativas | Concluídas | Falhas | Latência média (ms) | "
            "Tokens totais conhecidos |"
        ),
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in operational["aggregates"]:
        if row["group_type"] == "strategy":
            lines.append(
                f"| {row['group']} | {row['attempt_count']} | {row['completed_count']} | "
                f"{row['failed_count']} | {row['latency_ms']['mean']} | "
                f"{row['total_tokens']['total_known_tokens']} |"
            )

    interval_audit = operational["request_interval_audit"]
    minimum = interval_audit["minimum_observed_seconds"]
    configured = interval_audit["configured_minimum_seconds"]
    if minimum is None or configured is None:
        lines.append("- Intervalo entre inícios: indisponível.")
    else:
        lines.append(
            f"- Intervalo entre inícios: mínimo observado {minimum:.6f} s; mínimo configurado "
            f"{configured:.6f} s; desvio {interval_audit['minimum_deviation_seconds']:.6f} s; "
            f"intervalos abaixo do configurado: {interval_audit['below_configured_minimum_count']}."
        )
    lines.extend(
        [
            interval_audit["interpretation"],
            "",
            (
                "| Tentativa | História | Estratégia | Estado | Latência (ms) | Entrada | Saída | "
                "Total | Intervalo anterior (s) | Erro |"
            ),
            "|---|---|---|---|---:|---:|---:|---:|---:|---|",
        ]
    )
    for row in report["rows"]:
        if row["attempt_id"] is None:
            continue
        interval = row["interval_since_previous_start_seconds"]
        token_values = [row["input_tokens"], row["output_tokens"], row["total_tokens"]]
        token_text = [str(value) if value is not None else "—" for value in token_values]
        lines.append(
            f"| `{row['attempt_id']}` | {row['sample_id']} | {row['strategy']} | "
            f"{row['status']} | {row['latency_ms']} | {token_text[0]} | {token_text[1]} | "
            f"{token_text[2]} | {interval if interval is not None else '—'} | "
            f"`{row['error_code'] or '—'}` |"
        )

    lines.extend(["", "### Diagnóstico de falhas", ""])
    if operational["failure_diagnostics"]:
        for diagnostic in operational["failure_diagnostics"]:
            lines.append(
                f"- `{diagnostic['sample_id']}` / {diagnostic['strategy']}: "
                f"`{diagnostic['error_code']}`, "
                f"latência {diagnostic['latency_ms']} ms, tokens conhecidos "
                f"{diagnostic['total_tokens']}; "
                f"HTTP status não persistido. {diagnostic['interpretation']}"
            )
    else:
        lines.append("- Nenhuma falha operacional registrada.")
    lines.append(f"- HTTP 503: {operational['http_status_diagnostic']['interpretation']}")
    return lines


def render_markdown(report: dict[str, Any]) -> str:
    aggregates = report["aggregates"]["groups"]
    strategies = [row for row in aggregates if row["group_type"] == "strategy"]
    categories = [row for row in aggregates if row["group_type"] == "category"]
    category_strategies = [row for row in aggregates if row["group_type"] == "category_strategy"]
    lines = [
        f"# Relatório experimental — {report.get('experiment_id') or 'sem experimento'}",
        "",
        "## Estado dos dados",
        "",
        f"- Execuções reais registradas: {report['real_execution_count']}",
        f"- Execuções fake (excluídas das métricas): {report['fake_execution_count']}",
        f"- Execuções reais concluídas: {report['completed_real_count']}",
        f"- Execuções reais com avaliação adjudicada: {report['adjudicated_count']}",
        f"- Execuções reais com revisão individual assistida aprovada: {report['assisted_review_count']}",
        (
            f"- Combinações ainda não executadas: {report['not_run_combinations']}/"
            f"{report['planned_combinations']}"
        ),
        f"- Tentativas ainda marcadas como iniciadas: {report['started_real_count']}",
        "",
        report["note"],
        (
            "Achados adicionais são reportados separadamente; aceitação suplementar não altera "
            "FP, TP ou FN estritos."
        ),
    ]
    lines.extend(_render_operational_section(report))
    lines.extend(
        [
            "",
            "## Comparação por estratégia",
            "",
            (
                "| Estratégia | P (TP/TP+FP) | R (TP/TP+FN) | F1 | Critérios | Regras | "
                "Sustentação | Validade BDD | Alucinação |"
            ),
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    if strategies:
        for row in strategies:
            lines.append(
                (
                    "| {strategy} | {precision} | {recall} | {f1} | "
                    "{criteria} | {rules} | {support} | {bdd} | {hallucination} |"
                ).format(
                    strategy=row["group"],
                    precision=_format_metric(row["precision"]),
                    recall=_format_metric(row["recall"]),
                    f1=_format_metric(row["f1"]),
                    criteria=_format_metric(row["acceptance_criteria_coverage"]),
                    rules=_format_metric(row["reference_rule_coverage"]),
                    support=_format_metric(row["criterion_support_rate"]),
                    bdd=_format_metric(row["bdd_validity"]),
                    hallucination=_format_metric(row["hallucination_rate"]),
                )
            )
    else:
        lines.append(
            "| — | N/A (0/0) | N/A (0/0) | N/A (0/0) | N/A (0/0) | N/A (0/0) | N/A (0/0) | N/A (0/0) | N/A (0/0) |"
        )
    lines.extend(
        [
            "",
            "## Consolidação por categoria",
            "",
            (
                "| Categoria | Execuções | P | R | F1 | Critérios | Regras | Sustentação | "
                "Validade BDD | Taxa de alucinação |"
            ),
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in categories:
        lines.append(
            (
                "| {category} | {count} | {precision} | {recall} | {f1} | "
                "{criteria} | {rules} | {support} | {bdd} | {hallucination} |"
            ).format(
                category=row["group"],
                count=row["execution_count"],
                precision=_format_metric(row["precision"]),
                recall=_format_metric(row["recall"]),
                f1=_format_metric(row["f1"]),
                criteria=_format_metric(row["acceptance_criteria_coverage"]),
                rules=_format_metric(row["reference_rule_coverage"]),
                support=_format_metric(row["criterion_support_rate"]),
                bdd=_format_metric(row["bdd_validity"]),
                hallucination=_format_metric(row["hallucination_rate"]),
            )
        )
    lines.extend(
        [
            "",
            "## Estratégia dentro de cada categoria",
            "",
            (
                "| Categoria / estratégia | Execuções | P | R | F1 | Critérios | Regras | "
                "Sustentação | Validade BDD | Taxa de alucinação |"
            ),
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in category_strategies:
        lines.append(
            (
                "| {group} | {count} | {precision} | {recall} | {f1} | "
                "{criteria} | {rules} | {support} | {bdd} | {hallucination} |"
            ).format(
                group=row["group"],
                count=row["execution_count"],
                precision=_format_metric(row["precision"]),
                recall=_format_metric(row["recall"]),
                f1=_format_metric(row["f1"]),
                criteria=_format_metric(row["acceptance_criteria_coverage"]),
                rules=_format_metric(row["reference_rule_coverage"]),
                support=_format_metric(row["criterion_support_rate"]),
                bdd=_format_metric(row["bdd_validity"]),
                hallucination=_format_metric(row["hallucination_rate"]),
            )
        )
    lines.extend(
        [
            "",
            "## Achados adicionais — análise suplementar",
            "",
            "| Estratégia | Aceitos / revisados |",
            "|---|---:|",
        ]
    )
    for row in strategies:
        lines.append(f"| {row['group']} | {_format_metric(row['additional_finding_acceptance'])} |")
    if not strategies:
        lines.append("| — | N/A (0/0) |")
    lines.extend(
        [
            "",
            "## Resultados por história",
            "",
            (
                "| História | Categoria | Estratégia | Estado | P | R | F1 | "
                "Critérios | Regras | Sustentação | BDD | Alucinação |"
            ),
            "|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|:---|",
        ]
    )
    for row in report["rows"]:
        lines.append(
            (
                "| {sample} | {category} | {strategy} | {status}/{review} | "
                "{precision} | {recall} | {f1} | {criteria} | {rules} | {support} | {bdd} | {hallucination} |"
            ).format(
                sample=row["sample_id"],
                category=row["category"],
                strategy=row["strategy"],
                status=row["status"],
                review=row["annotation_status"],
                precision=_format_metric(row["precision"]),
                recall=_format_metric(row["recall"]),
                f1=_format_metric(row["f1"]),
                criteria=_format_metric(row["acceptance_criteria_coverage"]),
                rules=_format_metric(row["reference_rule_coverage"]),
                support=_format_metric(row["criterion_support_rate"]),
                bdd=_format_metric(row["bdd_validity"]),
                hallucination=_format_metric(row["hallucination_rate"]),
            )
        )
    pair_report = report["semantic_pair_comparison"]
    lines.extend(
        [
            "",
            "## Comparação semântica pareada",
            "",
            (
                f"Estado: `{pair_report['status']}`; pares avaliados: "
                f"{pair_report['comparison_count']}. Proveniência: "
                f"`{pair_report['provenance'] or 'N/A'}`. "
                f"{pair_report['interpretation']}"
            ),
            "",
            "| Par | História | Categoria | Issues | Critérios | Perguntas | Riscos | Equivalência geral |",
            "|---|---|---|---:|---:|---:|---:|---:|",
        ]
    )
    if pair_report["comparisons"]:
        for pair in pair_report["comparisons"]:
            values = ["Sim" if pair[key] else "Não" for key in PAIR_DIMENSIONS]
            lines.append(
                f"| {pair['comparison_id']} | {pair['sample_id']} | {pair['category']} | "
                + " | ".join(values)
                + " |"
            )
        lines.extend(["", "### Equivalência observada por dimensão", ""])
        lines.append("| Dimensão | Equivalentes / pares | Taxa |")
        lines.append("|---|---:|---:|")
        for summary in pair_report["dimension_summary"]:
            rate = (
                f"{summary['equivalence_rate']:.3f}"
                if summary["equivalence_rate"] is not None
                else "N/A"
            )
            lines.append(
                f"| {summary['dimension']} | {summary['equivalent_count']}/"
                f"{summary['assessed_count']} | {rate} |"
            )
        lines.extend(["", "### Diferenças registradas nos pares", ""])
        for pair in pair_report["comparisons"]:
            differences = "; ".join(pair["observed_differences"]) or "Nenhuma diferença registrada."
            lines.append(f"- `{pair['comparison_id']}` / {pair['sample_id']}: {differences}")
    else:
        lines.append("| — | — | — | N/A | N/A | N/A | N/A | N/A |")
    lines.extend(
        [
            "",
            "## Líder observado por dimensão",
            "",
            "Os líderes abaixo resultam dos agregados observados; não são testes de significância.",
            "Empate e dados insuficientes são reportados sem forçar vencedor.",
            "",
            "| Escopo | Dimensão | Direção preferida | Zero-shot | Few-shot | Líder observado |",
            "|---|---|---|---:|---:|---|",
        ]
    )
    for item in report["comparison_winners"]:
        zero = item["by_strategy"]["ZERO_SHOT"]["value"]
        few = item["by_strategy"]["FEW_SHOT"]["value"]
        zero_text = f"{zero:.3f}" if zero is not None else "N/A"
        few_text = f"{few:.3f}" if few is not None else "N/A"
        lines.append(
            f"| {item['scope']} | {item['dimension']} | {item['preferred_direction']} | "
            f"{zero_text} | {few_text} | {item['observed_leader']} |"
        )
    failures = [record for record in report["executions"] if record["status"] == "failed"]
    lines.extend(["", "## Falhas e limitações", ""])
    if failures:
        for record in failures:
            lines.append(
                f"- `{record['sample_id']}` / {record['strategy']}: `{record['error_code']}` "
                f"(tentativa {record['attempt']}; latência {record['latency_ms']} ms)."
            )
    else:
        lines.append(
            "- Nenhuma falha registrada."
            if report["executions"]
            else "- Nenhuma execução registrada."
        )
    if report["started_real_count"]:
        lines.append(
            "- Há tentativas iniciadas sem evento final; retome o experimento para "
            "registrá-las como interrompidas."
        )
    lines.extend(
        [
            "",
            "## Gráficos",
            "",
            f"- [Métricas semânticas por estratégia]({report.get('experiment_id')}-semantic-metrics.svg)",
            f"- [Indicadores operacionais por estratégia]({report.get('experiment_id')}-operational-comparison.svg)",
            f"- [Equivalência semântica nos pares]({report.get('experiment_id')}-pair-equivalence.svg)",
            "",
            (
                "- A validade BDD é estrutural (Dado/Quando/Então preenchidos); "
                "nenhum parser Gherkin foi executado."
            ),
            (
                "- Amostra pequena, sintética, uma execução por par e avaliação humana limitam "
                "a generalização; não há teste de significância."
            ),
            (
                "- A avaliação semântica foi individual, assistida por IA e aprovada após a coleta; "
                "não representa duas avaliações independentes, concordância interavaliadoras ou adjudicação."
            ),
            (
                "- As comparações de pares medem equivalência, não superioridade. A amostra tem "
                "cinco pares completos; uma resposta válida ficou sem par por falha da tentativa correspondente."
            ),
            (
                "- Métricas de afirmações factuais usam o inventário proposto aprovado; segmentação "
                "atômica/exaustiva pode afetar a taxa de alucinação."
            ),
            (
                "- Tokens são desconhecidos na tentativa incompleta; não há status HTTP ou finish_reason "
                "persistidos para confirmar HTTP 503 ou a causa específica da saída incompleta."
            ),
            (
                "- Cobertura de regra é presença de representação por pelo menos um critério associado; "
                "qualificações parciais não alteram o cálculo binário."
            ),
            "",
        ]
    )
    return "\n".join(lines)


def _svg_bar_chart(
    title: str,
    rows: list[tuple[str, float | None, float | None, float]],
    output_path: Path,
    value_max: float = 1.0,
) -> None:
    width = 960
    left = 270
    chart_width = 540
    row_height = 58
    top = 82
    height = top + row_height * max(1, len(rows)) + 36
    colors = {"ZERO_SHOT": "#2563eb", "FEW_SHOT": "#e11d48"}
    elements = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="32" y="42" font-family="sans-serif" font-size="24" font-weight="700">{html.escape(title)}</text>',
        f'<text x="{left}" y="66" font-family="sans-serif" font-size="12" fill="#555">Cada dimensão usa escala própria; os valores absolutos aparecem junto às barras.</text>',
    ]
    for index, (label, zero, few, display_max) in enumerate(rows):
        y = top + index * row_height
        elements.append(
            f'<text x="24" y="{y + 24}" font-family="sans-serif" font-size="14">{html.escape(label)}</text>'
        )
        scale = max(display_max, 1e-12)
        for strategy, value, offset in (("ZERO_SHOT", zero, 0), ("FEW_SHOT", few, 22)):
            if value is None:
                elements.append(
                    f'<text x="{left}" y="{y + offset + 15}" font-family="sans-serif" font-size="11" fill="#555">{strategy}: N/A</text>'
                )
                continue
            bar_width = min(chart_width, chart_width * max(value, 0) / scale)
            elements.append(
                f'<rect x="{left}" y="{y + offset}" width="{bar_width:.2f}" height="16" rx="3" fill="{colors[strategy]}"/>'
            )
            elements.append(
                f'<text x="{left + bar_width + 8:.2f}" y="{y + offset + 13}" font-family="sans-serif" font-size="11" fill="#333">{strategy} {value:.3f}</text>'
            )
    elements.append("</svg>")
    output_path.write_text("\n".join(elements) + "\n", encoding="utf-8")


def _write_chart_exports(report: dict[str, Any], output_dir: Path) -> list[Path]:
    experiment_id = report.get("experiment_id") or "unstarted"
    groups = {
        row["group"]: row
        for row in report["aggregates"]["groups"]
        if row["group_type"] == "strategy"
    }
    charts: list[Path] = []
    semantic_specs = (
        ("Precision", "precision"),
        ("Recall", "recall"),
        ("F1", "f1"),
        ("Cobertura de critérios", "acceptance_criteria_coverage"),
        ("Cobertura de regras", "reference_rule_coverage"),
        ("Sustentação", "criterion_support_rate"),
        ("Validade BDD", "bdd_validity"),
        ("Taxa de alucinação", "hallucination_rate"),
    )
    semantic_rows = [
        (
            label,
            groups.get("ZERO_SHOT", {}).get(key, {}).get("value"),
            groups.get("FEW_SHOT", {}).get(key, {}).get("value"),
            1.0,
        )
        for label, key in semantic_specs
    ]
    semantic_path = output_dir / f"{experiment_id}-semantic-metrics.svg"
    _svg_bar_chart("Métricas semânticas por estratégia", semantic_rows, semantic_path)
    charts.append(semantic_path)

    operations = {
        row["group"]: row
        for row in report["operational"]["aggregates"]
        if row["group_type"] == "strategy"
    }
    operational_rows = []
    for label, dimension in (
        ("Taxa de conclusão", "completion_rate"),
        ("Latência média (ms)", "latency_ms"),
        ("Tokens totais médios conhecidos", "total_tokens"),
    ):
        values = {}
        for strategy in ("ZERO_SHOT", "FEW_SHOT"):
            group = operations.get(strategy, {})
            if dimension == "completion_rate":
                value = group.get("completion_rate", {}).get("value")
            elif dimension == "latency_ms":
                value = group.get("latency_ms", {}).get("mean")
            else:
                tokens = group.get("total_tokens", {})
                count = tokens.get("known_attempts", 0)
                value = tokens.get("total_known_tokens", 0) / count if count else None
            values[strategy] = value
        display_max = max((value or 0 for value in values.values()), default=1) or 1
        operational_rows.append(
            (label, values["ZERO_SHOT"], values["FEW_SHOT"], display_max)
        )
    operations_path = output_dir / f"{experiment_id}-operational-comparison.svg"
    _svg_bar_chart("Indicadores operacionais por estratégia", operational_rows, operations_path)
    charts.append(operations_path)

    pair_rows = report["semantic_pair_comparison"]["dimension_summary"]
    if pair_rows and report["semantic_pair_comparison"]["comparison_count"]:
        pair_chart_rows = [
            (
                row["dimension"],
                row["equivalent_count"] / row["assessed_count"],
                None,
                1.0,
            )
            for row in pair_rows
            if row["assessed_count"]
        ]
        pair_path = output_dir / f"{experiment_id}-pair-equivalence.svg"
        _svg_bar_chart("Equivalência semântica nos pares", pair_chart_rows, pair_path)
        charts.append(pair_path)
    return charts


def write_exports(report: dict[str, Any], output_dir: Path) -> tuple[Path, Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    experiment_id = report.get("experiment_id") or "unstarted"
    json_path = output_dir / f"{experiment_id}.json"
    csv_path = output_dir / f"{experiment_id}.csv"
    markdown_path = output_dir / f"{experiment_id}.md"
    _atomic_write(
        json_path,
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
    )
    fields = [
        "attempt_id",
        "sample_id",
        "category",
        "strategy",
        "status",
        "started_at",
        "finished_at",
        "interval_since_previous_start_seconds",
        "annotation_status",
        "supplementary_review_status",
        "review_mode",
        "provenance",
        "approval_set_sha256",
        "reviewer_ref",
        "reviewed_on",
        "model_requested",
        "model_id",
        "prompt_version",
        "prompt_sha256",
        "generation_config",
        "latency_ms",
        "input_tokens",
        "output_tokens",
        "total_tokens",
        "error_code",
        "generated_output",
        "issue_tp",
        "issue_fp",
        "issue_fn",
        "precision",
        "recall",
        "f1",
        "acceptance_criteria_coverage",
        "reference_rule_coverage",
        "criterion_support_rate",
        "bdd_validity",
        "hallucination_rate",
        "additional_finding_acceptance",
    ]
    from io import StringIO

    csv_buffer = StringIO()
    writer = csv.DictWriter(csv_buffer, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    for row in report["rows"]:
        flattened = dict(row)
        for field in fields:
            if field in flattened and isinstance(flattened[field], dict):
                flattened[field] = _format_metric(flattened[field])
        for field in fields:
            if isinstance(flattened.get(field), (dict, list)):
                flattened[field] = json.dumps(flattened[field], ensure_ascii=False, sort_keys=True)
        writer.writerow(flattened)
    _atomic_write(csv_path, csv_buffer.getvalue())
    _atomic_write(markdown_path, render_markdown(report))
    _write_chart_exports(report, output_dir)
    pair_comparison = report.get("semantic_pair_comparison", {})
    if pair_comparison.get("comparisons"):
        pair_csv_path = output_dir / f"{experiment_id}-semantic-pairs.csv"
        pair_fields = [
            "comparison_id",
            "sample_id",
            "category",
            "blind_response_ids",
            "left_attempt_id",
            "left_strategy",
            "right_attempt_id",
            "right_strategy",
            *PAIR_DIMENSIONS,
            "observed_differences",
            "provenance",
            "review_mode",
            "approval_set_sha256",
            "reviewer_ref",
            "reviewed_on",
        ]
        pair_buffer = StringIO()
        pair_writer = csv.DictWriter(pair_buffer, fieldnames=pair_fields)
        pair_writer.writeheader()
        for pair in pair_comparison["comparisons"]:
            pair_writer.writerow(
                {
                    **pair,
                    "blind_response_ids": json.dumps(pair["blind_response_ids"], ensure_ascii=False),
                    "observed_differences": json.dumps(pair["observed_differences"], ensure_ascii=False),
                }
            )
        _atomic_write(pair_csv_path, pair_buffer.getvalue())
    return json_path, csv_path, markdown_path
