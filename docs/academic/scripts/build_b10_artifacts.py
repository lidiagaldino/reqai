#!/usr/bin/env python3
"""Rebuild B10 operational tables and SVG figures from the checked exports."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import statistics
import sys
from datetime import datetime
from pathlib import Path


EXPERIMENT_ID = "b10-pilot-b021-20261206"
STRATEGIES = ("ZERO_SHOT", "FEW_SHOT")
ROOT = Path(__file__).resolve().parents[3]
RUN_DIR = ROOT / "research" / "experiments" / "runs" / EXPERIMENT_ID
MANIFEST_PATH = RUN_DIR / "manifest.json"
EXECUTIONS_PATH = RUN_DIR / "executions.jsonl"
EXPORT_JSON_PATH = ROOT / "research" / "results" / f"{EXPERIMENT_ID}.json"
EXPORT_CSV_PATH = ROOT / "research" / "results" / f"{EXPERIMENT_ID}.csv"
EXPORT_MD_PATH = ROOT / "research" / "results" / f"{EXPERIMENT_ID}.md"
ACADEMIC_DIR = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalized_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def load_source() -> tuple[dict, list[dict], dict]:
    if not all(path.is_file() for path in (MANIFEST_PATH, EXECUTIONS_PATH, EXPORT_JSON_PATH, EXPORT_CSV_PATH, EXPORT_MD_PATH)):
        raise FileNotFoundError(f"B10 source artifacts are missing under {RUN_DIR}")
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    if manifest.get("experiment_id") != EXPERIMENT_ID:
        raise ValueError("B10 manifest experiment_id does not match the requested run")
    if manifest.get("is_fake") is not False or manifest.get("provider") != "gemini":
        raise ValueError("B10 source is not identified as a real Gemini run")

    # The run manifest records the exact B02/protocol files used for the pilot.
    # Resolve those paths from the research directory and fail closed on drift.
    for relative_path, expected_hash in manifest.get("dataset_sha256", {}).items():
        source_path = ROOT / "research" / relative_path
        if not source_path.is_file():
            raise FileNotFoundError(f"Frozen B02 source file is missing: {relative_path}")
        actual_hash = sha256(source_path)
        if actual_hash != expected_hash:
            raise ValueError(f"B02 source hash mismatch for {relative_path}")

    events: list[dict] = []
    for line_number, line in enumerate(EXECUTIONS_PATH.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError as error:
            raise ValueError(f"Invalid JSONL at line {line_number}") from error
        if event.get("experiment_id") != EXPERIMENT_ID:
            raise ValueError(f"Unexpected experiment_id at line {line_number}")
        events.append(event)

    by_attempt: dict[str, list[dict]] = {}
    for event in events:
        by_attempt.setdefault(event["attempt_id"], []).append(event)
    attempts = []
    for attempt_id, attempt_events in by_attempt.items():
        started = [event for event in attempt_events if event.get("status") == "started"]
        finished = [event for event in attempt_events if event.get("status") in {"completed", "failed"}]
        if len(started) != 1 or len(finished) != 1 or len(attempt_events) != 2:
            raise ValueError(f"Attempt {attempt_id} does not have exactly one start and one terminal event")
        start, final = started[0], finished[0]
        for field in ("sample_id", "category", "strategy", "provider", "model_id", "prompt_sha256", "schema_sha256"):
            if start.get(field) != final.get(field):
                raise ValueError(f"Attempt {attempt_id} changed {field} between events")
        if final.get("is_fake") is not False or final.get("provider") != "gemini":
            raise ValueError(f"Attempt {attempt_id} is not a real Gemini attempt")
        if final.get("strategy") not in STRATEGIES:
            raise ValueError(f"Unexpected strategy in attempt {attempt_id}")
        if final.get("model_requested") != manifest.get("model_requested"):
            raise ValueError(f"Attempt {attempt_id} model does not match the manifest")
        if final.get("schema_version") != manifest.get("schema_version") or final.get("schema_sha256") != manifest.get("schema_sha256"):
            raise ValueError(f"Attempt {attempt_id} schema does not match the manifest")
        prompt_manifest = {item["strategy"]: item for item in manifest.get("prompts", [])}
        prompt = prompt_manifest.get(final["strategy"])
        if not prompt or final.get("prompt_version") != prompt.get("version") or final.get("prompt_sha256") != prompt.get("sha256"):
            raise ValueError(f"Attempt {attempt_id} prompt does not match the manifest")
        if final.get("generation_config") != manifest.get("generation_config"):
            raise ValueError(f"Attempt {attempt_id} generation config does not match the manifest")
        final["_start_timestamp"] = start.get("started_at")
        attempts.append(final)

    attempts.sort(key=lambda item: (item.get("_start_timestamp", ""), item["attempt_id"]))
    planned_calls = manifest.get("planned_calls")
    if len(attempts) != planned_calls:
        raise ValueError(f"Expected {planned_calls} terminal attempts, found {len(attempts)}")
    if len(manifest.get("evaluation_sample_ids", [])) != 6:
        raise ValueError("B02 evaluation set is not the documented six-story sample")

    grouped: dict[str, dict[str, list[dict]]] = {}
    for attempt in attempts:
        grouped.setdefault(attempt["sample_id"], {}).setdefault(attempt["strategy"], []).append(attempt)
    if set(grouped) != set(manifest["evaluation_sample_ids"]):
        raise ValueError("Attempt sample IDs do not match the manifest evaluation sample")
    if any(set(strategies) != set(STRATEGIES) for strategies in grouped.values()):
        raise ValueError("Each sample must have one attempt for each strategy")
    if any(len(strategy_attempts) != 1 for strategies in grouped.values() for strategy_attempts in strategies.values()):
        raise ValueError("Duplicate sample/strategy attempts found; this report expects the original 12-call pilot")

    # Use the existing experiment JSON export as the data source and reconcile
    # each row with both the append-only log and the published CSV export.
    export = json.loads(EXPORT_JSON_PATH.read_text(encoding="utf-8"))
    if export.get("experiment_id") != EXPERIMENT_ID:
        raise ValueError("B10 JSON export experiment_id does not match the requested run")
    if export.get("real_execution_count") != len(attempts):
        raise ValueError("B10 JSON export and append-only log have different attempt counts")
    if export.get("fake_execution_count") != 0:
        raise ValueError("B10 JSON export includes fake executions")
    exported_attempts = export.get("executions", [])
    raw_by_id = {item["attempt_id"]: item for item in attempts}
    exported_by_id = {item["attempt_id"]: item for item in exported_attempts}
    if set(raw_by_id) != set(exported_by_id) or len(exported_by_id) != len(exported_attempts):
        raise ValueError("B10 JSON export attempt IDs do not match the terminal log events")
    matched_fields = (
        "sample_id", "category", "strategy", "status", "provider", "model_id", "is_fake",
        "model_requested", "prompt_version", "prompt_sha256", "schema_version", "schema_sha256", "generation_config",
        "latency_ms", "input_tokens", "output_tokens", "total_tokens", "error_code",
    )
    for attempt_id, exported in exported_by_id.items():
        raw = raw_by_id[attempt_id]
        for field in matched_fields:
            if exported.get(field) != raw.get(field):
                raise ValueError(f"B10 JSON export disagrees with log for {attempt_id}.{field}")
        if normalized_timestamp(exported["started_at"]) != normalized_timestamp(raw["started_at"]):
            raise ValueError(f"B10 JSON export disagrees with log for {attempt_id}.started_at")
        exported["_start_timestamp"] = exported["started_at"]

    with EXPORT_CSV_PATH.open(encoding="utf-8", newline="") as source:
        csv_rows = list(csv.DictReader(source))
    csv_by_id = {row["attempt_id"]: row for row in csv_rows}
    if set(csv_by_id) != set(exported_by_id) or len(csv_by_id) != len(csv_rows):
        raise ValueError("B10 CSV export attempt IDs do not match the JSON export")
    for attempt_id, row in csv_by_id.items():
        exported = exported_by_id[attempt_id]
        for field in ("sample_id", "category", "strategy", "status", "error_code"):
            if (row.get(field) or None) != (exported.get(field) or None):
                raise ValueError(f"B10 CSV export disagrees with JSON for {attempt_id}.{field}")
        for field in ("latency_ms", "input_tokens", "output_tokens", "total_tokens"):
            csv_value = int(row[field]) if row.get(field) else None
            if csv_value != exported.get(field):
                raise ValueError(f"B10 CSV export disagrees with JSON for {attempt_id}.{field}")
        criteria = (exported.get("output") or {}).get("criteria", [])
        if criteria:
            valid_count = sum(is_structural_bdd_criterion(item) for item in criteria)
            expected_bdd = f"{valid_count / len(criteria):.3f} ({valid_count}/{len(criteria)})"
        else:
            expected_bdd = "N/A (0/0)"
        if row.get("bdd_validity") != expected_bdd:
            raise ValueError(f"B10 CSV BDD validity disagrees with JSON for {attempt_id}")
    report_text = EXPORT_MD_PATH.read_text(encoding="utf-8")
    if EXPERIMENT_ID not in report_text or "métricas semânticas" not in report_text.casefold():
        raise ValueError("B10 Markdown export is missing expected experiment/provenance sections")
    attempts = sorted(exported_attempts, key=lambda item: (item.get("_start_timestamp", ""), item["attempt_id"]))
    return manifest, attempts, export


def is_structural_bdd_criterion(criterion: dict) -> bool:
    given = criterion.get("given")
    when = criterion.get("when")
    then = criterion.get("then")
    return (
        isinstance(given, list)
        and bool(given)
        and all(isinstance(item, str) and item.strip() for item in given)
        and isinstance(when, str)
        and bool(when.strip())
        and isinstance(then, list)
        and bool(then)
        and all(isinstance(item, str) and item.strip() for item in then)
    )


def summarize(attempts: list[dict]) -> dict[str, dict]:
    summary: dict[str, dict] = {}
    for strategy in (*STRATEGIES, "OVERALL"):
        selected = attempts if strategy == "OVERALL" else [item for item in attempts if item["strategy"] == strategy]
        completed = [item for item in selected if item["status"] == "completed"]
        failed = [item for item in selected if item["status"] == "failed"]
        latencies = [item["latency_ms"] for item in selected if isinstance(item.get("latency_ms"), (int, float))]
        criteria = [
            criterion
            for attempt in completed
            for criterion in (attempt.get("output") or {}).get("criteria", [])
        ]
        valid_bdd = sum(is_structural_bdd_criterion(item) for item in criteria)
        token_sums = {
            name: sum(item[name] for item in selected if isinstance(item.get(name), int))
            for name in ("input_tokens", "output_tokens", "total_tokens")
        }
        summary[strategy] = {
            "attempts": len(selected),
            "completed": len(completed),
            "failed": len(failed),
            "completion_rate": len(completed) / len(selected) if selected else None,
            "failure_rate": len(failed) / len(selected) if selected else None,
            "latency_mean_ms": statistics.mean(latencies) if latencies else None,
            "latency_median_ms": statistics.median(latencies) if latencies else None,
            "latency_min_ms": min(latencies) if latencies else None,
            "latency_max_ms": max(latencies) if latencies else None,
            "known_input_tokens": token_sums["input_tokens"],
            "known_output_tokens": token_sums["output_tokens"],
            "known_total_tokens": token_sums["total_tokens"],
            "attempts_with_unknown_total_tokens": sum(item.get("total_tokens") is None for item in selected),
            "bdd_valid_criteria": valid_bdd,
            "bdd_total_criteria": len(criteria),
        }
    return summary


def elapsed_intervals(attempts: list[dict]) -> list[dict]:
    result = []
    prior = None
    for attempt in attempts:
        current = normalized_timestamp(attempt["_start_timestamp"])
        seconds = None if prior is None else (current - prior).total_seconds()
        result.append({"attempt": attempt, "interval_seconds": seconds})
        prior = current
    return result


def make_csv(summary: dict[str, dict]) -> str:
    fields = ["scope", *summary["OVERALL"].keys()]
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for scope in (*STRATEGIES, "OVERALL"):
        writer.writerow({"scope": scope, **summary[scope]})
    return stream.getvalue()


def fmt(value, digits: int = 3) -> str:
    if value is None:
        return "N/A"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def fmt_metric(metric: dict) -> str:
    value = metric.get("value")
    numerator = metric.get("numerator", 0)
    denominator = metric.get("denominator", 0)
    if value is None:
        return f"N/A ({numerator}/{denominator})"
    return f"{value:.3f} ({numerator}/{denominator})"


def semantic_csv(report: dict) -> str:
    metric_fields = (
        "precision",
        "recall",
        "f1",
        "acceptance_criteria_coverage",
        "reference_rule_coverage",
        "criterion_support_rate",
        "bdd_validity",
        "hallucination_rate",
    )
    groups = report["aggregates"]["groups"]
    rows = [
        row
        for row in groups
        if row["group_type"] in {"strategy", "category", "category_strategy"}
    ]
    fields = ["group_type", "group", "execution_count", "semantically_reviewed_count"]
    fields.extend(
        field
        for metric in metric_fields
        for field in (f"{metric}_numerator", f"{metric}_denominator", metric)
    )
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        flattened = {
            "group_type": row["group_type"],
            "group": row["group"],
            "execution_count": row["execution_count"],
            "semantically_reviewed_count": row["semantically_reviewed_count"],
        }
        for metric in metric_fields:
            value = row[metric]
            flattened[f"{metric}_numerator"] = value["numerator"]
            flattened[f"{metric}_denominator"] = value["denominator"]
            flattened[metric] = value["value"]
        writer.writerow(flattened)
    return stream.getvalue()


def make_markdown(
    manifest: dict,
    attempts: list[dict],
    summary: dict[str, dict],
    source_hashes: dict,
    report: dict,
) -> str:
    rows = []
    for strategy in STRATEGIES:
        item = summary[strategy]
        rows.append(
            f"| {strategy} | {item['attempts']} | {item['completed']} | {item['failed']} | "
            f"{fmt(item['completion_rate'] * 100)}% | {fmt(item['latency_mean_ms'])} | "
            f"{fmt(item['latency_median_ms'])} | {item['known_total_tokens']} | "
            f"{item['attempts_with_unknown_total_tokens']} | "
            f"{item['bdd_valid_criteria']}/{item['bdd_total_criteria']} |"
        )
    all_intervals = [entry["interval_seconds"] for entry in elapsed_intervals(attempts) if entry["interval_seconds"] is not None]
    below_configured = sum(value < manifest["min_request_interval_seconds"] for value in all_intervals)
    overall = summary["OVERALL"]
    semantically_reviewed_count = report.get("semantically_reviewed_count", 0)
    groups = report.get("aggregates", {}).get("groups", [])
    semantic_strategies = [row for row in groups if row["group_type"] == "strategy"]
    semantic_categories = [row for row in groups if row["group_type"] == "category"]
    semantic_category_strategies = [
        row for row in groups if row["group_type"] == "category_strategy"
    ]
    metric_columns = (
        ("P", "precision"),
        ("R", "recall"),
        ("F1", "f1"),
        ("Critérios", "acceptance_criteria_coverage"),
        ("Regras", "reference_rule_coverage"),
        ("Sustentação", "criterion_support_rate"),
        ("BDD", "bdd_validity"),
        ("Sem suporte", "hallucination_rate"),
    )
    metric_header = " | ".join(label for label, _ in metric_columns)
    metric_alignment = "|---|" + "---:|" * len(metric_columns)

    def metric_cells(row: dict) -> str:
        return " | ".join(fmt_metric(row[key]) for _, key in metric_columns)

    lines = [
        f"# Tabela e figuras reproduzíveis — {EXPERIMENT_ID}",
        "",
        "Dados calculados a partir do export JSON oficial do experimento; cada tentativa é conferida com o log JSONL append-only e o CSV existente. A execução não faz chamadas de rede nem altera os artefatos-fonte.",
        "",
        "## Resumo operacional",
        "",
        "| Estratégia | Tentativas | Concluídas | Falhas | Conclusão | Latência média (ms) | Mediana (ms) | Tokens totais conhecidos | Tentativas sem tokens | BDD estrutural válido |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        *rows,
        "",
        f"Total: **{overall['completed']}/{overall['attempts']} concluídas**; {overall['failed']} falha(s); latência média {fmt(overall['latency_mean_ms'])} ms, mediana {fmt(overall['latency_median_ms'])} ms, mínimo {fmt(overall['latency_min_ms'], 0)} ms, máximo {fmt(overall['latency_max_ms'], 0)} ms. Tokens conhecidos: {overall['known_total_tokens']}; tentativas com tokens desconhecidos: {overall['attempts_with_unknown_total_tokens']}.",
        "",
        f"BDD é somente estrutural (campos Given/When/Then não vazios): {overall['bdd_valid_criteria']}/{overall['bdd_total_criteria']}. Não houve parsing Gherkin nem avaliação de qualidade semântica.",
        "",
        "A revisão consolidada foi aprovada em 2026-12-07 para o conjunto v2 vinculado ao hash registrado no relatório de pesquisa. O mapa foi revelado somente após essa aprovação. As classificações continuam com proveniência `ai_assisted_proposal` e representam uma revisão humana individual assistida por IA, sem avaliação independente ou adjudicação.",
        "",
        f"Intervalo mínimo observado entre timestamps UTC persistidos: {fmt(min(all_intervals), 6)} s; intervalo declarado: {fmt(manifest['min_request_interval_seconds'], 6)} s; intervalos menores: {below_configured}. O instante monotônico da invocação ao provider não foi persistido, portanto o intervalo de parede não comprova o espaçamento exato das chamadas.",
        "",
        "## Métricas semânticas",
        "",
        (
            "As métricas semânticas permanecem N/A, pois não há revisão semântica aprovada."
            if semantically_reviewed_count == 0
            else f"As {semantically_reviewed_count} respostas válidas foram aprovadas no conjunto de revisão individual assistida por IA, com proveniência `ai_assisted_proposal`. A consolidação abaixo usa numeradores e denominadores do avaliador versionado; isso não corresponde a avaliações independentes ou adjudicação."
        ),
        "",
        "### Métricas por estratégia",
        "",
        f"| Estratégia | {metric_header} |",
        metric_alignment,
        *[
            f"| {row['group']} | {metric_cells(row)} |"
            for row in semantic_strategies
        ],
        "",
        "### Métricas por categoria",
        "",
        f"| Categoria | {metric_header} |",
        metric_alignment,
        *[
            f"| {row['group']} | {metric_cells(row)} |"
            for row in semantic_categories
        ],
        "",
        "### Estratégia por categoria",
        "",
        f"| Categoria / estratégia | {metric_header} |",
        metric_alignment,
        *[
            f"| {row['group']} | {metric_cells(row)} |"
            for row in semantic_category_strategies
        ],
        "",
        "### Resultados por história e estratégia",
        "",
        f"| História | Categoria | Estratégia | Estado de revisão | {metric_header} |",
        "|---|---|---|---|" + "---:|" * len(metric_columns),
        *[
            f"| {row['sample_id']} | {row['category']} | {row['strategy']} | {row['annotation_status']} | "
            + " | ".join(fmt_metric(row[key]) for _, key in metric_columns)
            + " |"
            for row in report.get("rows", [])
        ],
        "",
        "Cobertura de regras permanece binária por presença de representação: ao menos um critério associado. Anotações de cobertura parcial não mudam numeradores nem denominadores.",
        "",
        "### Comparação semântica dos cinco pares",
        "",
        "Equivalência é uma comparação de semelhança, não uma métrica direcional de superioridade.",
        "",
        "| Par | História | Issues | Critérios | Perguntas | Riscos | Equivalência geral |",
        "|---|---|---:|---:|---:|---:|---:|",
        *[
            f"| {pair['comparison_id']} | {pair['sample_id']} | "
            + " | ".join("Sim" if pair[key] else "Não" for key in (
                "issue_equivalence", "criterion_equivalence", "question_equivalence",
                "risk_equivalence", "overall_semantic_equivalence",
            ))
            + " |"
            for pair in report.get("semantic_pair_comparison", {}).get("comparisons", [])
        ],
        "",
        "| Dimensão | Equivalentes / pares | Taxa |",
        "|---|---:|---:|",
        *[
            f"| {row['dimension']} | {row['equivalent_count']}/{row['assessed_count']} | "
            + (fmt(row["equivalence_rate"]) if row["equivalence_rate"] is not None else "N/A")
            + " |"
            for row in report.get("semantic_pair_comparison", {}).get("dimension_summary", [])
        ],
        "",
        "### Líder observado por dimensão",
        "",
        "| Escopo | Dimensão | Zero-shot | Few-shot | Líder observado |",
        "|---|---|---:|---:|---|",
        *[
            f"| {item['scope']} | {item['dimension']} | "
            f"{fmt(item['by_strategy']['ZERO_SHOT']['value'])} | "
            f"{fmt(item['by_strategy']['FEW_SHOT']['value'])} | {item['observed_leader']} |"
            for item in report.get("comparison_winners", [])
        ],
        "",
        "### Interpretação e limitações semânticas",
        "",
        "- A avaliação foi individual, assistida por IA e aprovada após a coleta; não houve duas avaliações independentes, concordância entre avaliadores ou adjudicação.",
        "- A amostra tem seis histórias sintéticas e uma observação por estratégia; uma tentativa zero-shot falhou. Não há teste de significância nem base para causalidade ou generalização.",
        "- A taxa factual usa o inventário proposto aprovado (93 afirmações); atomicidade e exaustividade da segmentação limitam sua interpretação.",
        "- BDD é estrutural; cobertura de regras indica presença de representação e não cobertura completa de cenários.",
        "- [Relatório final JSON/CSV/Markdown e gráficos](../../../research/results/b10-pilot-b021-20261206.md).",
        "",
        "## Figuras",
        "",
        "- [Estado das tentativas por estratégia](../figures/b10-status-by-strategy.svg)",
        "- [Latência agregada por estratégia](../figures/b10-latency-by-strategy.svg)",
        "- [Métricas semânticas por estratégia](../../../research/results/b10-pilot-b021-20261206-semantic-metrics.svg)",
        "- [Comparação operacional por estratégia](../../../research/results/b10-pilot-b021-20261206-operational-comparison.svg)",
        "- [Equivalência nos pares](../../../research/results/b10-pilot-b021-20261206-pair-equivalence.svg)",
        "",
        "## Proveniência reproduzível",
        "",
        f"- Experimento: `{manifest['experiment_id']}`; provedor `{manifest['provider']}`; modelo solicitado `{manifest['model_requested']}`; `is_fake=false`.",
        f"- Chamadas planejadas: {manifest['planned_calls']}; chamadas observadas: {len(attempts)}.",
        f"- Manifesto SHA-256: `{source_hashes['manifest']}`.",
        f"- Log JSONL SHA-256: `{source_hashes['executions']}`.",
        f"- Export JSON SHA-256: `{source_hashes['export_json']}`.",
        f"- Export CSV SHA-256: `{source_hashes['export_csv']}`.",
        f"- Export Markdown SHA-256: `{source_hashes['export_md']}`.",
        "- Os hashes B02/protocolo registrados no manifesto são conferidos pelo gerador antes de produzir saídas.",
        "- Regenerar a partir da raiz: `python3 docs/academic/scripts/build_b10_artifacts.py`; conferir reprodutibilidade: `python3 docs/academic/scripts/build_b10_artifacts.py --check`.",
        "",
    ]
    return "\n".join(lines)


def svg_status(summary: dict[str, dict]) -> str:
    width, height = 800, 390
    plot_x, plot_y, plot_w, plot_h = 190, 75, 470, 220
    rows = [("ZERO_SHOT", 125), ("FEW_SHOT", 225)]
    scale = plot_w / 6
    colors = {"completed": "#2563eb", "failed": "#dc2626"}
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="title desc" viewBox="0 0 800 390">',
        '<title id="title">Estado das tentativas B10 por estratégia</title>',
        '<desc id="desc">Barras empilhadas de tentativas concluídas e falhas. Zero-shot tem cinco concluídas e uma falha; few-shot tem seis concluídas e nenhuma falha.</desc>',
        '<rect width="800" height="390" fill="#ffffff"/>',
        '<text x="40" y="35" font-family="sans-serif" font-size="20" font-weight="700" fill="#111827">B10: estado das tentativas por estratégia</text>',
    ]
    for tick in range(0, 7, 1):
        x = plot_x + tick * scale
        parts.append(f'<line x1="{x:.1f}" y1="{plot_y}" x2="{x:.1f}" y2="{plot_y + plot_h}" stroke="#e5e7eb"/>')
        parts.append(f'<text x="{x:.1f}" y="{plot_y + plot_h + 24}" text-anchor="middle" font-family="sans-serif" font-size="12" fill="#4b5563">{tick}</text>')
    for strategy, y in rows:
        item = summary[strategy]
        parts.append(f'<text x="{plot_x - 12}" y="{y + 24}" text-anchor="end" font-family="sans-serif" font-size="14" fill="#111827">{strategy}</text>')
        done_w = item["completed"] * scale
        fail_w = item["failed"] * scale
        parts.append(f'<rect x="{plot_x}" y="{y}" width="{done_w:.1f}" height="42" rx="4" fill="{colors["completed"]}"/>')
        if fail_w:
            parts.append(f'<rect x="{plot_x + done_w:.1f}" y="{y}" width="{fail_w:.1f}" height="42" rx="4" fill="{colors["failed"]}"/>')
        parts.append(f'<text x="{plot_x + done_w / 2:.1f}" y="{y + 27}" text-anchor="middle" font-family="sans-serif" font-size="13" font-weight="700" fill="#ffffff">{item["completed"]} concluídas</text>')
        if item["failed"]:
            parts.append(f'<text x="{plot_x + done_w + fail_w / 2:.1f}" y="{y + 27}" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="700" fill="#ffffff">{item["failed"]}</text>')
    parts.extend([
        f'<line x1="{plot_x}" y1="{plot_y + plot_h}" x2="{plot_x + plot_w}" y2="{plot_y + plot_h}" stroke="#374151"/>',
        f'<text x="{plot_x + plot_w / 2}" y="{plot_y + plot_h + 48}" text-anchor="middle" font-family="sans-serif" font-size="13" fill="#374151">Tentativas (n)</text>',
        '<rect x="190" y="340" width="14" height="14" fill="#2563eb"/><text x="211" y="352" font-family="sans-serif" font-size="12" fill="#374151">Concluída</text>',
        '<rect x="305" y="340" width="14" height="14" fill="#dc2626"/><text x="326" y="352" font-family="sans-serif" font-size="12" fill="#374151">Falha</text>',
        '<text x="40" y="378" font-family="sans-serif" font-size="11" fill="#6b7280">Fonte: log B10. Cada estratégia teve seis tentativas; uma falha zero-shot.</text>',
        '</svg>',
    ])
    return "\n".join(parts) + "\n"


def svg_latency(summary: dict[str, dict]) -> str:
    left, top, plot_w, plot_h = 180, 75, 500, 245
    max_ms = 12000
    scale = plot_w / max_ms
    rows = [("ZERO_SHOT", 130), ("FEW_SHOT", 245)]
    colors = {"ZERO_SHOT": "#2563eb", "FEW_SHOT": "#7c3aed"}
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="title desc" viewBox="0 0 800 420">',
        '<title id="title">Latência agregada por estratégia no piloto B10</title>',
        '<desc id="desc">Barras horizontais com média e mediana da latência por estratégia, agregadas sobre seis tentativas cada. A média inclui as tentativas concluídas e a falha. Não há identificação por história ou resposta.</desc>',
        '<rect width="800" height="420" fill="#ffffff"/>',
        '<text x="40" y="35" font-family="sans-serif" font-size="20" font-weight="700" fill="#111827">B10: latência agregada por estratégia</text>',
    ]
    for tick in range(0, 5):
        value = tick * 3000
        y = top + plot_h - value / max_ms * plot_h
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_w}" y2="{y:.1f}" stroke="#e5e7eb"/>')
        parts.append(f'<text x="{left - 10}" y="{y + 4:.1f}" text-anchor="end" font-family="sans-serif" font-size="11" fill="#4b5563">{value // 1000}s</text>')
    for strategy, y in rows:
        item = summary[strategy]
        mean_x = left + item["latency_mean_ms"] * scale
        median_x = left + item["latency_median_ms"] * scale
        parts.append(f'<text x="{left - 12}" y="{y + 18}" text-anchor="end" font-family="sans-serif" font-size="12" fill="#111827">{strategy}</text>')
        parts.append(f'<rect x="{left}" y="{y}" width="{item["latency_mean_ms"] * scale:.1f}" height="26" rx="4" fill="{colors[strategy]}"/>')
        parts.append(f'<line x1="{median_x:.1f}" y1="{y - 4}" x2="{median_x:.1f}" y2="{y + 30}" stroke="#111827" stroke-width="3"/>')
        label_x = min(mean_x + 8, left + plot_w - 38)
        parts.append(f'<text x="{label_x:.1f}" y="{y + 18}" font-family="sans-serif" font-size="11" fill="#ffffff">{item["latency_mean_ms"] / 1000:.2f}s</text>')
    parts.extend([
        f'<line x1="{left}" y1="{top + plot_h}" x2="{left + plot_w}" y2="{top + plot_h}" stroke="#374151"/>',
        '<rect x="180" y="355" width="14" height="14" fill="#4b5563"/><text x="201" y="367" font-family="sans-serif" font-size="12" fill="#374151">Média (barra); mediana (traço)</text>',
        '<text x="40" y="402" font-family="sans-serif" font-size="11" fill="#6b7280">n=6 por estratégia. Média inclui a falha. Valores agregados; sem ligação a histórias.</text>',
        '</svg>',
    ])
    return "\n".join(parts) + "\n"


def build_outputs() -> dict[Path, str]:
    manifest, attempts, export = load_source()
    summary = summarize(attempts)
    overall_source_summary = export["operational"]["summary"]
    expected_counts = {
        "attempt_count": summary["OVERALL"]["attempts"],
        "completed_count": summary["OVERALL"]["completed"],
        "failed_count": summary["OVERALL"]["failed"],
        "latency_ms": summary["OVERALL"]["latency_mean_ms"],
    }
    for field, expected in expected_counts.items():
        observed = overall_source_summary[field]
        if field == "latency_ms":
            observed = observed["mean"]
        if observed != expected:
            raise ValueError(f"B10 JSON export operational summary disagrees on {field}")
    if overall_source_summary["total_tokens"]["total_known_tokens"] != summary["OVERALL"]["known_total_tokens"]:
        raise ValueError("B10 JSON export token total disagrees with execution rows")

    source_hashes = {
        "manifest": sha256(MANIFEST_PATH),
        "executions": sha256(EXECUTIONS_PATH),
        "export_json": sha256(EXPORT_JSON_PATH),
        "export_csv": sha256(EXPORT_CSV_PATH),
        "export_md": sha256(EXPORT_MD_PATH),
    }
    metrics = {
        "experiment_id": EXPERIMENT_ID,
        "source": {
            "manifest": str(MANIFEST_PATH.relative_to(ROOT)),
            "manifest_sha256": source_hashes["manifest"],
            "executions": str(EXECUTIONS_PATH.relative_to(ROOT)),
            "executions_sha256": source_hashes["executions"],
            "export_json": str(EXPORT_JSON_PATH.relative_to(ROOT)),
            "export_json_sha256": source_hashes["export_json"],
            "export_csv": str(EXPORT_CSV_PATH.relative_to(ROOT)),
            "export_csv_sha256": source_hashes["export_csv"],
            "export_markdown": str(EXPORT_MD_PATH.relative_to(ROOT)),
            "export_markdown_sha256": source_hashes["export_md"],
        },
        "provider": manifest["provider"],
        "model_requested": manifest["model_requested"],
        "is_fake": manifest["is_fake"],
        "planned_calls": manifest["planned_calls"],
        "semantically_reviewed_count": export.get(
            "semantically_reviewed_count", export.get("adjudicated_count", 0)
        ),
        "semantic_metrics_status": export.get("semantic_pairing", {}).get(
            "semantic_metrics_status", "pending_human_review"
        ),
        "approval_set_sha256": next(
            (row["approval_set_sha256"] for row in export.get("rows", []) if row.get("approval_set_sha256")),
            None,
        ),
        "semantic_aggregates": export.get("aggregates", {}).get("groups", []),
        "semantic_pair_comparison": export.get("semantic_pair_comparison", {}),
        "comparison_winners": export.get("comparison_winners", []),
        "summary": summary,
    }
    outputs = {
        ACADEMIC_DIR / "data" / "b10-operational-summary.json": json.dumps(metrics, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        ACADEMIC_DIR / "data" / "b10-operational-summary.csv": make_csv(summary),
        ACADEMIC_DIR / "tables" / "b10-operational-summary.md": make_markdown(
            manifest,
            attempts,
            summary,
            source_hashes,
            export,
        ),
        ACADEMIC_DIR / "data" / "b10-semantic-summary.csv": semantic_csv(export),
        ACADEMIC_DIR / "figures" / "b10-status-by-strategy.svg": svg_status(summary),
        ACADEMIC_DIR / "figures" / "b10-latency-by-strategy.svg": svg_latency(summary),
    }
    return outputs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if generated artifacts differ from current source")
    args = parser.parse_args()
    try:
        outputs = build_outputs()
    except (OSError, ValueError, KeyError) as error:
        print(f"B10 artifact generation failed: {error}", file=sys.stderr)
        return 1

    stale = []
    for path, contents in outputs.items():
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != contents:
                stale.append(path)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(contents, encoding="utf-8")
            print(f"wrote {path.relative_to(ROOT)}")
    if stale:
        for path in stale:
            print(f"stale or missing: {path.relative_to(ROOT)}", file=sys.stderr)
        return 1
    if args.check:
        print(f"B10 academic artifacts match {EXECUTIONS_PATH.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
