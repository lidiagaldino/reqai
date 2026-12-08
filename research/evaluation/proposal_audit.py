"""Offline structural audit and human-review form builder for B10 proposals.

This module deliberately does not read the internal blind map or decide whether
any proposed semantic judgment is correct. It validates IDs, source alignment,
coverage partitions, arithmetic, and the pending state of proposals.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

from pydantic import ValidationError

from research.evaluation.models import (
    AdditionalFindingReview,
    CriterionSupportDecision,
    RuleCoverageDecision,
    SemanticMatch,
)

EXPERIMENT_ID = "b10-pilot-b021-20261206"
METHOD_VERSION = "b12-assisted-semantic-review-v0.1"
METHOD_APPROVED_ON = "2026-12-07"
METHOD_APPROVER_REF = "reviewer-01"
PROPOSAL_FILES = {
    "respostas-proposta.jsonl",
    "justificativas-proposta.jsonl",
    "pares-proposta.jsonl",
    "metricas-preliminares.json",
    "RELATORIO-REVISAO.md",
}
METRIC_KEYS = (
    "tp",
    "fp",
    "fn",
    "criteria_match",
    "criteria_expected",
    "rules_covered",
    "rules_expected",
    "supported",
    "criteria_generated",
    "facts",
    "unsupported",
)
PAIR_DIMENSIONS = (
    "issue_equivalence",
    "criterion_equivalence",
    "question_equivalence",
    "risk_equivalence",
    "overall_semantic_equivalence",
)


def _json(data: bytes | str) -> Any:
    return json.loads(data)


def _jsonl(data: bytes | str) -> list[dict[str, Any]]:
    text = data.decode("utf-8") if isinstance(data, bytes) else data
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def _normalized(value: Any) -> Any:
    """Ignore null-valued serialization defaults added by Pydantic."""
    if isinstance(value, dict):
        return {key: _normalized(item) for key, item in value.items() if item is not None}
    if isinstance(value, list):
        return [_normalized(item) for item in value]
    return value


def _canonical(value: Any) -> str:
    return json.dumps(_normalized(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _canonical_exact(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _unique_by_id(rows: list[dict[str, Any]], key: str, label: str, errors: list[str]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for row in rows:
        identifier = row.get(key)
        if not isinstance(identifier, str) or not identifier:
            errors.append(f"{label}: empty or missing {key}")
            continue
        if identifier in result:
            errors.append(f"{label}: duplicate {key} {identifier}")
        result[identifier] = row
    return result


def _archive_files(path: Path, errors: list[str]) -> tuple[dict[str, bytes], str]:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            errors.append("ZIP contains duplicate member names")
        for name in names:
            member = PurePosixPath(name)
            if member.name != name or ".." in member.parts or name.startswith("/"):
                errors.append(f"ZIP contains unsafe member path: {name}")
        found = {name: archive.read(name) for name in names if name in PROPOSAL_FILES}
    missing = sorted(PROPOSAL_FILES - set(found))
    if missing:
        errors.append("ZIP missing required files: " + ", ".join(missing))
    return found, digest


def _read_repo_jsonl(root: Path, relative: str) -> list[dict[str, Any]]:
    return _jsonl((root / relative).read_bytes())


def _validate_pair_partition(
    proposal: dict[str, Any],
    generated_ids: set[str],
    expected_ids: set[str],
    kind: str,
    response_id: str,
    errors: list[str],
) -> None:
    matches = proposal.get(f"{kind}_matches", [])
    generated_key = f"unmatched_generated_{kind}_ids"
    expected_key = f"unmatched_expected_{kind}_ids"
    unmatched_generated = proposal.get(generated_key, [])
    unmatched_expected = proposal.get(expected_key, [])
    generated_matches = [item.get("generated_id") for item in matches]
    expected_matches = [item.get("expected_id") for item in matches]
    label = f"{response_id} {kind}"
    if len(generated_matches) != len(set(generated_matches)):
        errors.append(f"{label}: generated IDs matched more than once")
    if len(expected_matches) != len(set(expected_matches)):
        errors.append(f"{label}: expected IDs matched more than once")
    if len(unmatched_generated) != len(set(unmatched_generated)):
        errors.append(f"{label}: duplicate unmatched generated IDs")
    if len(unmatched_expected) != len(set(unmatched_expected)):
        errors.append(f"{label}: duplicate unmatched expected IDs")
    if set(generated_matches) & set(unmatched_generated):
        errors.append(f"{label}: generated ID both matched and unmatched")
    if set(expected_matches) & set(unmatched_expected):
        errors.append(f"{label}: expected ID both matched and unmatched")
    if set(generated_matches) | set(unmatched_generated) != generated_ids:
        errors.append(f"{label}: generated IDs are not fully classified")
    if set(expected_matches) | set(unmatched_expected) != expected_ids:
        errors.append(f"{label}: expected IDs are not fully classified")
    if not set(generated_matches + unmatched_generated) <= generated_ids:
        errors.append(f"{label}: references unknown generated IDs")
    if not set(expected_matches + unmatched_expected) <= expected_ids:
        errors.append(f"{label}: references unknown expected IDs")


def _proposal_counts(
    annotation: dict[str, Any], justification: dict[str, Any]
) -> dict[str, int]:
    claims = justification.get("factual_claims", [])
    return {
        "tp": len(annotation.get("issue_matches", [])),
        "fp": len(annotation.get("unmatched_generated_issue_ids", [])),
        "fn": len(annotation.get("unmatched_expected_issue_ids", [])),
        "criteria_match": len(annotation.get("criterion_matches", [])),
        "criteria_expected": len(annotation.get("criterion_matches", []))
        + len(annotation.get("unmatched_expected_criterion_ids", [])),
        "rules_covered": sum(bool(row.get("covered_by_generated_criteria")) for row in annotation.get("rule_coverage", [])),
        "rules_expected": len(annotation.get("rule_coverage", [])),
        "supported": sum(bool(row.get("supported_or_labeled_as_hypothesis")) for row in annotation.get("criterion_support", [])),
        "criteria_generated": len(annotation.get("criterion_support", [])),
        "facts": len(claims),
        "unsupported": sum(row.get("supported") is False for row in claims),
    }


def _validate_summary_arithmetic(
    name: str,
    metric_rows: list[dict[str, Any]],
    included_ids: set[str],
    summary: dict[str, Any],
    errors: list[str],
) -> dict[str, int]:
    included = [row for row in metric_rows if row.get("id") in included_ids]
    totals = {key: sum(int(row.get(key, 0)) for row in included) for key in METRIC_KEYS}
    if totals != summary.get("counts"):
        errors.append(f"{name}: aggregate counts differ from per-response rows")
    counts = summary.get("counts", {})
    expected_metrics = {
        "precision": counts.get("tp", 0) / (counts.get("tp", 0) + counts.get("fp", 0))
        if counts.get("tp", 0) + counts.get("fp", 0)
        else None,
        "recall": counts.get("tp", 0) / (counts.get("tp", 0) + counts.get("fn", 0))
        if counts.get("tp", 0) + counts.get("fn", 0)
        else None,
        "f1": 2 * counts.get("tp", 0)
        / (2 * counts.get("tp", 0) + counts.get("fp", 0) + counts.get("fn", 0))
        if 2 * counts.get("tp", 0) + counts.get("fp", 0) + counts.get("fn", 0)
        else None,
        "coverage_criteria": counts.get("criteria_match", 0) / counts.get("criteria_expected", 0)
        if counts.get("criteria_expected", 0)
        else None,
        "coverage_rules": counts.get("rules_covered", 0) / counts.get("rules_expected", 0)
        if counts.get("rules_expected", 0)
        else None,
        "criterion_support": counts.get("supported", 0) / counts.get("criteria_generated", 0)
        if counts.get("criteria_generated", 0)
        else None,
        "unsupported_claim_rate_proposed": counts.get("unsupported", 0) / counts.get("facts", 0)
        if counts.get("facts", 0)
        else None,
    }
    for key, expected in expected_metrics.items():
        actual = summary.get("metrics", {}).get(key)
        if actual != expected:
            errors.append(f"{name}: metric {key} does not recalculate")
    return totals


def audit_package(package_path: Path, root: Path) -> dict[str, Any]:
    errors: list[str] = []
    files, archive_sha256 = _archive_files(package_path, errors)
    if errors and not files:
        return {"status": "invalid", "errors": errors, "archive_sha256": archive_sha256}

    proposals = _unique_by_id(
        _jsonl(files.get("respostas-proposta.jsonl", b"")),
        "blind_response_id",
        "response proposals",
        errors,
    )
    justifications = _unique_by_id(
        _jsonl(files.get("justificativas-proposta.jsonl", b"")),
        "blind_response_id",
        "justifications",
        errors,
    )
    pair_proposals = _unique_by_id(
        _jsonl(files.get("pares-proposta.jsonl", b"")),
        "comparison_id",
        "pair proposals",
        errors,
    )
    metrics = _json(files.get("metricas-preliminares.json", b"{}"))
    packet = _json((root / f"research/evaluation/blind/{EXPERIMENT_ID}/packet.json").read_bytes())
    blind_responses = _unique_by_id(packet["responses"], "blind_response_id", "blind packet", errors)
    blind_pairs = _unique_by_id(
        _read_repo_jsonl(root, f"research/evaluation/blind/{EXPERIMENT_ID}/pairs.jsonl"),
        "comparison_id",
        "blind pairs",
        errors,
    )
    references = {row["sample_id"]: row for row in _read_repo_jsonl(root, "research/annotations/references.jsonl")}
    samples = {row["id"]: row for row in _read_repo_jsonl(root, "research/datasets/evaluation.jsonl")}

    if set(proposals) != set(blind_responses):
        errors.append("response proposal IDs do not exactly match the 11 blind packet IDs")
    if set(justifications) != set(blind_responses):
        errors.append("justification IDs do not exactly match the blind packet IDs")
    if set(pair_proposals) != set(blind_pairs):
        errors.append("comparison proposal IDs do not exactly match the five blind pairs")

    criterion_evidence_count = 0
    criterion_evidence_literal_count = 0
    for response_id, response in blind_responses.items():
        annotation = proposals.get(response_id)
        justification = justifications.get(response_id)
        if annotation is None or justification is None:
            continue
        sample_id = justification.get("sample_id")
        if sample_id != response.get("reference", {}).get("sample_id"):
            errors.append(f"{response_id}: proposed sample ID differs from blind packet")
        sample = samples.get(sample_id)
        reference = references.get(sample_id)
        if sample is None or reference is None:
            errors.append(f"{response_id}: proposal points to unknown sample/reference {sample_id}")
            continue
        for field in ("story", "context", "title", "locale", "confirmed_rules", "confirmed_answers"):
            if _canonical(response.get("input", {}).get(field)) != _canonical(sample.get(field)):
                errors.append(f"{response_id}: blind packet {field} differs from frozen sample {sample_id}")
        for field, value in reference.items():
            if field.startswith("expected_") and _canonical(response["reference"].get(field)) != _canonical(value):
                errors.append(f"{response_id}: packet {field} differs from frozen reference {sample_id}")
        if _canonical(response["reference"].get("rubric_version")) != _canonical(reference.get("rubric_version")):
            errors.append(f"{response_id}: packet rubric version differs from frozen reference")
        if justification.get("provenance") != "ai_assisted_proposal":
            errors.append(f"{response_id}: proposal provenance is missing or changed")

        generated_output = response["generated_output"]
        input_snapshot = response.get("input", {})
        confirmed_rule_texts = [
            row.get("text", "") for row in input_snapshot.get("confirmed_rules", [])
        ]
        for criterion in generated_output.get("criteria", []):
            for evidence in criterion.get("evidence", []):
                criterion_evidence_count += 1
                source = evidence.get("source")
                quote = evidence.get("quote", "")
                if source in {"story", "context"}:
                    literal = bool(quote) and quote in input_snapshot.get(source, "")
                elif source == "confirmed_rule":
                    literal = bool(quote) and any(quote in text for text in confirmed_rule_texts)
                else:
                    literal = False
                if literal:
                    criterion_evidence_literal_count += 1
                else:
                    errors.append(
                        f"{response_id} {criterion.get('id')}: criterion evidence is not a literal quote from its declared source"
                    )
        generated_issue_ids = {row["id"] for row in generated_output.get("issues", [])}
        expected_issue_ids = {row["id"] for row in response["reference"].get("expected_issues", [])}
        generated_criterion_ids = {row["id"] for row in generated_output.get("criteria", [])}
        expected_criterion_ids = {row["id"] for row in response["reference"].get("expected_criteria", [])}
        expected_rule_ids = {row["id"] for row in response["reference"].get("expected_rules", [])}
        _validate_pair_partition(annotation, generated_issue_ids, expected_issue_ids, "issue", response_id, errors)
        _validate_pair_partition(annotation, generated_criterion_ids, expected_criterion_ids, "criterion", response_id, errors)

        rules = annotation.get("rule_coverage", [])
        rule_ids = [row.get("expected_rule_id") for row in rules]
        if len(rule_ids) != len(set(rule_ids)) or set(rule_ids) != expected_rule_ids:
            errors.append(f"{response_id}: rule coverage does not classify each frozen rule exactly once")
        if any(not set(row.get("covered_by_generated_criteria", [])) <= generated_criterion_ids for row in rules):
            errors.append(f"{response_id}: rule coverage points to an unknown generated criterion")
        support_rows = annotation.get("criterion_support", [])
        support_ids = [row.get("generated_id") for row in support_rows]
        if len(support_ids) != len(set(support_ids)) or set(support_ids) != generated_criterion_ids:
            errors.append(f"{response_id}: criterion support does not classify each generated criterion exactly once")

        claim_rows = justification.get("factual_claims", [])
        proposed_unsupported = sum(row.get("supported") is False for row in claim_rows)
        if annotation.get("factual_claims_reviewed") != len(claim_rows):
            errors.append(f"{response_id}: factual claim denominator differs from the linked claim list")
        if annotation.get("unsupported_factual_claims") != proposed_unsupported:
            errors.append(f"{response_id}: unsupported factual claim count differs from linked claim list")
        if annotation.get("review_status") != "pending" or annotation.get("reviewer_ref") is not None:
            errors.append(f"{response_id}: proposal is not marked pending without reviewer")
        for claim in claim_rows:
            if not isinstance(claim.get("claim"), str) or not isinstance(claim.get("supported"), bool):
                errors.append(f"{response_id}: malformed factual-claim proposal")

    for comparison_id, proposal in pair_proposals.items():
        canonical_pair = blind_pairs.get(comparison_id)
        if canonical_pair is None:
            continue
        for field in ("left_response_id", "right_response_id"):
            if proposal.get(field) != canonical_pair.get(field):
                errors.append(f"{comparison_id}: proposed {field} differs from blind pair artifact")
            if proposal.get(field) not in blind_responses:
                errors.append(f"{comparison_id}: references unknown blind response")
        if proposal.get("left_response_id") == proposal.get("right_response_id"):
            errors.append(f"{comparison_id}: pair repeats the same response")
        if any(not isinstance(proposal.get(field), bool) for field in PAIR_DIMENSIONS):
            errors.append(f"{comparison_id}: one or more proposed comparison fields are not booleans")
        differences = proposal.get("observed_differences")
        if not isinstance(differences, list) or any(not isinstance(item, str) for item in differences):
            errors.append(f"{comparison_id}: observed_differences must be a list of strings")
        if proposal.get("review_status") != "pending" or proposal.get("reviewer_ref") is not None:
            errors.append(f"{comparison_id}: pair proposal is not pending without reviewer")

    metric_rows = metrics.get("per_response", [])
    metric_by_id = _unique_by_id(metric_rows, "id", "per-response metrics", errors)
    for response_id, annotation in proposals.items():
        justification = justifications.get(response_id)
        metric_row = metric_by_id.get(response_id)
        if not justification or not metric_row:
            errors.append(f"{response_id}: missing proposed metric row or justification")
            continue
        counts = _proposal_counts(annotation, justification)
        if any(metric_row.get(key) != value for key, value in counts.items()):
            errors.append(f"{response_id}: per-response metric counts do not recalculate")

    complete_pair_response_ids = {
        response_id
        for pair in blind_pairs.values()
        for response_id in (pair.get("left_response_id"), pair.get("right_response_id"))
    }
    all_ids = set(blind_responses)
    all_totals = _validate_summary_arithmetic(
        "all_valid", metric_rows, all_ids, metrics.get("all_valid", {}), errors
    )
    paired_totals = _validate_summary_arithmetic(
        "complete_pairs", metric_rows, complete_pair_response_ids, metrics.get("complete_pairs", {}), errors
    )

    execution_log = root / f"research/experiments/runs/{EXPERIMENT_ID}/executions.jsonl"
    output_digests: dict[str, int] = {}
    for row in _read_repo_jsonl(root, str(execution_log.relative_to(root))):
        output = row.get("output")
        if output is not None:
            digest = hashlib.sha256(_canonical_exact(output).encode("utf-8")).hexdigest()
            output_digests[digest] = output_digests.get(digest, 0) + 1
    output_matches = {}
    for response_id, response in blind_responses.items():
        digest = hashlib.sha256(_canonical_exact(response["generated_output"]).encode("utf-8")).hexdigest()
        output_matches[response_id] = output_digests.get(digest, 0)
        if output_matches[response_id] != 1:
            errors.append(f"{response_id}: blind response does not map to exactly one output-only record in the original log")

    claim_total = sum(len(row.get("factual_claims", [])) for row in justifications.values())
    unsupported_total = sum(
        sum(item.get("supported") is False for item in row.get("factual_claims", []))
        for row in justifications.values()
    )
    nested_schema_checks = 0
    for response_id, annotation in proposals.items():
        try:
            for key in ("issue_matches", "criterion_matches"):
                for row in annotation.get(key, []):
                    SemanticMatch.model_validate(row)
                    nested_schema_checks += 1
            for row in annotation.get("rule_coverage", []):
                RuleCoverageDecision.model_validate(row)
                nested_schema_checks += 1
            for row in annotation.get("criterion_support", []):
                CriterionSupportDecision.model_validate(row)
                nested_schema_checks += 1
        except ValidationError as error:
            errors.append(f"{response_id}: nested annotation-schema validation failed: {error}")
    for response_id, justification in justifications.items():
        try:
            for row in justification.get("additional_finding_reviews_proposed", []):
                AdditionalFindingReview.model_validate(row)
                nested_schema_checks += 1
        except ValidationError as error:
            errors.append(f"{response_id}: additional-finding schema validation failed: {error}")
    warnings = [
        "Pareamentos, sustentação, cobertura, equivalência dos pares e suporte factual continuam sendo propostas assistidas por IA; checagens mecânicas não provam sua correção semântica.",
        "O schema EvaluationAnnotation vigente não representa o pacote como anotação final: experiment_id, attempt_id e strategy estão ausentes por desenho; blind_response_id/reviewer_ref são campos extras; o enum review_status não prevê revisão humana individual assistida por IA.",
        "O repositório não possui schema para o formulário proposto de comparação de pares.",
        "A proveniência aparece nas justificativas por resposta e nas métricas preliminares; os registros de decisão de resposta e par não têm campo próprio. Os formulários derivados acrescentam provenance: ai_assisted_proposal e mantêm status humano pendente.",
        "O protocolo manda contar afirmações factuais, mas não define a unidade. O pacote lista 93 afirmações (9 propostas como sem suporte), sem caminhos JSON ou spans de origem que demonstrem segmentação exaustiva e reproduzível.",
        "As dimensões dos pares e a equivalência geral são campos propostos; o protocolo atual não define schema de revisão humana nem regra de agregação para equivalência geral.",
        "A comparação das referências normaliza defaults nulos de serialização; alguns objetos de evidência no packet cego contêm source_id: null que não aparece no registro congelado original.",
    ]
    human_review_focus = [
        {
            "blind_response_id": "B10-R001",
            "generated_id": "C2",
            "observation": "O critério afirma rejeição pelo sistema após 30 dias; o contexto diz que a solicitação pode ser enviada até 30 dias. Confirmar se a consequência de rejeitar está implicada ou é uma decisão de comportamento adicional.",
        },
        {
            "blind_response_id": "B10-R009",
            "generated_id": "C3",
            "observation": "O critério afirma rejeição/bloqueio do sistema após 30 dias com base na mesma formulação de prazo máximo. Confirmar a consequência, separadamente do prazo em si.",
        },
        {
            "blind_response_id": "B10-R003",
            "generated_id": "C1",
            "observation": "A proposta pareia o critério com B02-EVAL-002-C02 (crédito exato), mas o mesmo critério também exibe a taxa após o pagamento; a proposta marca a sustentação como falsa. Validar se o núcleo ainda satisfaz o match sem apagar o detalhe não sustentado.",
        },
        {
            "blind_response_id": "B10-R007",
            "generated_id": "C2",
            "observation": "O critério insere automaticamente a pessoa na lista; o texto congelado diz que ela pode entrar, sem fixar o gatilho automático. A proposta marca o critério como não sustentado.",
        },
        {
            "blind_response_id": "B10-R008",
            "generated_id": "C1",
            "observation": "O critério ativa automaticamente a unidade ao processar status de instalação; a regra congelada só condiciona a ativação à instalação concluída. A proposta marca o critério como não sustentado.",
        },
        {
            "blind_response_id": "B10-R011",
            "generated_id": "C1/C3",
            "observation": "C1 adiciona indisponibilidade global após empréstimo e C3 especifica mensagem de indisponibilidade; o contexto só exige revalidar a disponibilidade. A proposta marca ambos como não sustentados.",
        },
    ]
    return {
        "experiment_id": EXPERIMENT_ID,
        "audit_type": "offline_structural_audit_only",
        "provenance": "ai_assisted_proposal",
        "official_semantic_results": False,
        "internal_blind_map_read": False,
        "archive_sha256": archive_sha256,
        "counts": {
            "blind_responses": len(blind_responses),
            "response_proposals": len(proposals),
            "justifications": len(justifications),
            "blind_pairs": len(blind_pairs),
            "pair_proposals": len(pair_proposals),
            "complete_pair_responses": len(complete_pair_response_ids),
            "unpaired_blind_responses": sorted(all_ids - complete_pair_response_ids),
            "factual_claims_proposed": claim_total,
            "unsupported_factual_claims_proposed": unsupported_total,
            "nested_decision_objects_validated_against_existing_models": nested_schema_checks,
        },
        "source_checks": {
            "sample_and_context_alignment": "pass" if not any("frozen sample" in item for item in errors) else "fail",
            "reference_alignment_after_nullable_default_normalization": "pass" if not any("frozen reference" in item for item in errors) else "fail",
            "criterion_evidence_quotes": {
                "literal_quotes": criterion_evidence_literal_count,
                "total_quotes": criterion_evidence_count,
            },
            "original_output_only_log_alignment": output_matches,
            "output_records_are_one_to_one": all(value == 1 for value in output_matches.values()),
        },
        "schema_checks": {
            "nested_current_model_objects": "pass" if nested_schema_checks == 112 else "fail",
            "nested_object_count": nested_schema_checks,
            "complete_final_annotation_schema": "not_applicable_to_blind_proposal_records",
            "pair_schema": "not_defined_in_repository",
        },
        "recalculated_proposal_counts": {
            "all_valid": all_totals,
            "complete_pairs": paired_totals,
        },
        "warnings": warnings,
        "human_review_focus": [
            {"provenance": "ai_assisted_proposal", "status": "needs_human_confirmation", **item}
            for item in human_review_focus
        ],
        "errors": errors,
        "status": "mechanically_consistent_proposals" if not errors else "structural_errors_found",
    }


def build_human_forms(package_path: Path, output_dir: Path) -> list[Path]:
    errors: list[str] = []
    files, _ = _archive_files(package_path, errors)
    if errors:
        raise ValueError("Cannot build forms from invalid archive: " + "; ".join(errors))
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Refusing to overwrite non-empty review directory: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)
    annotations = _unique_by_id(_jsonl(files["respostas-proposta.jsonl"]), "blind_response_id", "response proposals", errors)
    justifications = _unique_by_id(_jsonl(files["justificativas-proposta.jsonl"]), "blind_response_id", "justifications", errors)
    pairs = _unique_by_id(_jsonl(files["pares-proposta.jsonl"]), "comparison_id", "pair proposals", errors)
    if errors:
        raise ValueError("Cannot build forms: " + "; ".join(errors))

    response_forms: list[dict[str, Any]] = []
    markdown = [
        "# Formulários de revisão humana individual — propostas B10",
        "",
        f"Experimento `{EXPERIMENT_ID}`. Todos os valores preenchidos como proposta vieram de material marcado `ai_assisted_proposal`.",
        "",
        "**Método B12 v0.1 aprovado em 2026-12-07. Classificações ainda pendentes.** Para cada item, marque aceitar, alterar ou rejeitar e justifique alterações. Não preencha campos de revisão sem executar a revisão. Não use este material como duas avaliações independentes ou adjudicação.",
        "",
        "A resposta/contexto/gabarito estão no `packet.json` do pacote cego. A coluna de IDs e propostas abaixo não revela estratégia nem tentativa. O mapeamento interno não foi consultado.",
        "",
    ]
    for response_id in sorted(annotations):
        annotation = annotations[response_id]
        justification = justifications[response_id]
        decision_groups: dict[str, list[dict[str, Any]]] = {}
        for key in ("issue_matches", "criterion_matches", "rule_coverage", "criterion_support"):
            decision_groups[key] = [
                {"proposed_value": row, "decision": "pending", "human_value": None, "rationale": ""}
                for row in annotation.get(key, [])
            ]
        for key in (
            "unmatched_generated_issue_ids",
            "unmatched_expected_issue_ids",
            "unmatched_generated_criterion_ids",
            "unmatched_expected_criterion_ids",
        ):
            decision_groups[key] = [
                {"proposed_value": identifier, "decision": "pending", "human_value": None, "rationale": ""}
                for identifier in annotation.get(key, [])
            ]
        decision_groups["factual_claims"] = [
            {
                "proposed_value": claim,
                "decision": "pending",
                "human_supported": None,
                "response_json_path": "",
                "evidence_or_reason": "",
            }
            for claim in justification.get("factual_claims", [])
        ]
        decision_groups["additional_finding_reviews"] = [
            {"proposed_value": row, "decision": "pending", "human_value": None, "rationale": ""}
            for row in justification.get("additional_finding_reviews_proposed", [])
        ]
        response_forms.append(
            {
                "form_version": "b12-assisted-review-proposal-v0.1",
                "blind_response_id": response_id,
                "provenance": "ai_assisted_proposal",
                "review_mode": "single_human_ai_assisted_post_collection",
                "method_approval_record": "method-approval-record.json",
                "human_review": {
                    "status": "pending_human_validation",
                    "reviewer_ref": None,
                    "reviewed_on": None,
                    "method_approval": "approved",
                    "response_decision": "pending",
                },
                "proposal": annotation,
                "claim_proposals": justification["factual_claims"],
                "additional_finding_proposals": justification.get("additional_finding_reviews_proposed", []),
                "item_reviews": decision_groups,
            }
        )
        markdown.extend([f"## {response_id}", "", "Decisão da resposta: [ ] aceitar  [ ] alterar  [ ] rejeitar  | Revisor pseudônimo: __________ | Data: __________", "", "Motivo ou observação: __________________________________________________________", ""])
        for key, label in (
            ("issue_matches", "Matches de achados"),
            ("unmatched_generated_issue_ids", "Achados gerados sem match"),
            ("unmatched_expected_issue_ids", "Achados de referência sem match"),
            ("criterion_matches", "Matches de critérios"),
            ("unmatched_generated_criterion_ids", "Critérios gerados sem match"),
            ("unmatched_expected_criterion_ids", "Critérios de referência sem match"),
            ("rule_coverage", "Cobertura de regras"),
            ("criterion_support", "Sustentação dos critérios"),
        ):
            markdown.extend([f"### {label}", ""])
            rows = decision_groups[key]
            if not rows:
                markdown.extend(["- Nenhuma decisão proposta nesta seção.", ""])
            for row in rows:
                markdown.extend([f"- Proposta `{json.dumps(row['proposed_value'], ensure_ascii=False)}` — [ ] aceitar [ ] alterar [ ] rejeitar. Correção/justificativa: ____________________", ""])
        markdown.extend(["### Afirmações factuais", ""])
        for index, claim in enumerate(justification.get("factual_claims", []), start=1):
            markdown.extend([f"{index}. `{claim['claim']}` — suporte proposto: `{claim['supported']}`; decisão humana: [ ] aceitar [ ] alterar [ ] rejeitar; caminho JSON/span: __________; justificativa: __________", ""])
        markdown.extend(["### Achados adicionais propostos", ""])
        if not justification.get("additional_finding_reviews_proposed"):
            markdown.extend(["- Nenhum achado adicional proposto.", ""])
        for row in justification.get("additional_finding_reviews_proposed", []):
            markdown.extend([f"- `{json.dumps(row, ensure_ascii=False)}` — [ ] aceitar [ ] alterar [ ] rejeitar; justificativa: __________", ""])

    pair_forms: list[dict[str, Any]] = []
    markdown.extend(["# Comparações de pares completos", ""])
    for comparison_id in sorted(pairs):
        proposal = pairs[comparison_id]
        pair_forms.append(
            {
                "form_version": "b12-assisted-pair-review-proposal-v0.1",
                "comparison_id": comparison_id,
                "blind_response_ids": [proposal["left_response_id"], proposal["right_response_id"]],
                "provenance": "ai_assisted_proposal",
                "review_mode": "single_human_ai_assisted_post_collection",
                "method_approval_record": "method-approval-record.json",
                "human_review": {
                    "status": "pending_human_validation",
                    "reviewer_ref": None,
                    "reviewed_on": None,
                    "method_approval": "approved",
                    "pair_decision": "pending",
                },
                "proposal": proposal,
                "dimension_reviews": {
                    key: {"proposed_value": proposal[key], "decision": "pending", "human_value": None, "rationale": ""}
                    for key in (*PAIR_DIMENSIONS, "observed_differences")
                },
            }
        )
        markdown.extend([f"## {comparison_id}: {proposal['left_response_id']} × {proposal['right_response_id']}", "", f"Proposta de diferenças: {proposal.get('observed_differences', [])}", "", "Decisão sobre as diferenças: [ ] aceitar [ ] alterar [ ] rejeitar; justificativa: __________", "", "Decisão do par: [ ] aceitar  [ ] alterar  [ ] rejeitar | Revisor pseudônimo: __________ | Data: __________", ""])
        for field in PAIR_DIMENSIONS:
            markdown.extend([f"- `{field}` proposto `{proposal[field]}` — [ ] aceitar [ ] alterar [ ] rejeitar; valor/justificativa: __________", ""])

    response_path = output_dir / "response-review-forms.jsonl"
    pair_path = output_dir / "pair-review-forms.jsonl"
    markdown_path = output_dir / "human-review-forms.md"
    response_path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in response_forms), encoding="utf-8")
    pair_path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in pair_forms), encoding="utf-8")
    markdown_path.write_text("\n".join(markdown), encoding="utf-8")
    proposal_report_path = output_dir / "ai-proposal-report.md"
    proposal_report_path.write_bytes(files["RELATORIO-REVISAO.md"])
    readme_path = output_dir / "README.md"
    readme_path.write_text(
        "# Revisão B10 assistida — classificações pendentes\n\n"
        "1. O método `b12-assisted-semantic-review-v0.1` foi aprovado em 2026-12-07; o registro está em `method-approval-record.json`. Essa aprovação não aprova classificações.\n"
        "2. Revise individualmente cada decisão das 11 respostas em `response-review-forms.jsonl` ou `human-review-forms.md`, consultando o packet cego original. Registre revisor pseudônimo/data somente após a revisão real.\n"
        "3. Revise individualmente cada dimensão dos cinco pares em `pair-review-forms.jsonl` ou no Markdown. Não converta comparação de par em duas avaliações independentes.\n"
        "4. Preserve as propostas originais e sua proveniência `ai_assisted_proposal`; nunca preencha os formulários pendentes originais como se fossem adjudicados.\n"
        "5. Não revele estratégia/IDs de tentativa nem use o mapa interno até que todas as revisões cegas estejam concluídas e aprovadas.\n\n"
        "Classificações: pending_human_validation. Nenhuma decisão, identidade ou data de revisão das respostas/pares foi registrada. `ai-proposal-report.md` é uma cópia das justificativas recebidas no ZIP, não um parecer humano. Os arquivos JSONL são formulários de trabalho, ainda não compatíveis com o schema final de anotação.\n",
        encoding="utf-8",
    )
    method_approval_path = output_dir / "method-approval-template.md"
    method_approval_path.write_text(
        "# Registro de aprovação humana do adendo metodológico B12 v0.1\n\n"
        "Experimento: `b10-pilot-b021-20261206`\n\n"
        "A coleta terminou em 2026-12-06. A aprovação abaixo foi dada explicitamente pela usuária em 2026-12-07, após a coleta, e se refere à adoção integral da versão 0.1, incluindo o modo individual assistido e a convenção de contagem factual.\n\n"
        "- [x] Aprovo a avaliação humana individual assistida por IA pós-coleta v0.1.\n"
        "- [ ] Não aprovo; mantenho o protocolo vigente de duas avaliações independentes e adjudicação.\n"
        "- [ ] Solicito alterações antes de decidir.\n\n"
        f"Decisão: aprovada.\n\nIdentificador pseudônimo: `{METHOD_APPROVER_REF}`.\n\nData: {METHOD_APPROVED_ON}.\n\n"
        "Escopo: aprovação metodológica somente. Não aprova nem valida as classificações das 11 respostas ou dos cinco pares; essas decisões permanecem pendentes de revisão item a item.\n",
        encoding="utf-8",
    )
    method_record_path = output_dir / "method-approval-record.json"
    method_record_path.write_text(
        json.dumps(
            {
                "method_version": METHOD_VERSION,
                "experiment_id": EXPERIMENT_ID,
                "status": "approved",
                "approved_on": METHOD_APPROVED_ON,
                "approver_ref": METHOD_APPROVER_REF,
                "approval_source": "explicit_user_message_after_data_collection",
                "approval_scope": [
                    "single_human_ai_assisted_post_collection",
                    "factual_claim_counting_convention_v0.1",
                    "pair_comparison_dimensions_v0.1",
                ],
                "classification_approval": "pending_human_validation",
                "provenance_of_ai_proposals": "ai_assisted_proposal",
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return [response_path, pair_path, markdown_path, proposal_report_path, readme_path, method_approval_path, method_record_path]


def render_report(report: dict[str, Any]) -> str:
    counts = report["counts"]
    totals = report["recalculated_proposal_counts"]
    lines = [
        "# Auditoria offline das propostas de avaliação B10",
        "",
        f"Experimento: `{report['experiment_id']}`",
        f"Status mecânico: **{report['status']}**",
        f"Proveniência: `{report['provenance']}`; resultados semânticos oficiais: **não**.",
        f"SHA-256 do ZIP: `{report['archive_sha256']}`",
        "",
        "## Checagens quantitativas e de identidade",
        "",
        f"- Respostas cegas / propostas / justificativas: {counts['blind_responses']} / {counts['response_proposals']} / {counts['justifications']}",
        f"- Pares completos cegos / propostas: {counts['blind_pairs']} / {counts['pair_proposals']}",
        f"- Respostas nos pares completos: {counts['complete_pair_responses']}; sem par: {', '.join(counts['unpaired_blind_responses'])}",
        f"- Afirmações factuais listadas: {counts['factual_claims_proposed']}; propostas como sem suporte: {counts['unsupported_factual_claims_proposed']}",
        f"- Decisões estruturadas aninhadas validadas contra os modelos existentes: {counts['nested_decision_objects_validated_against_existing_models']}",
        f"- Vínculo de história/contexto e referência congelada: {report['source_checks']['sample_and_context_alignment']} / {report['source_checks']['reference_alignment_after_nullable_default_normalization']}",
        f"- Evidências literais dos critérios gerados: {report['source_checks']['criterion_evidence_quotes']['literal_quotes']}/{report['source_checks']['criterion_evidence_quotes']['total_quotes']}",
        f"- Respostas do packet localizadas uma única vez por conteúdo no log original (sem consultar estratégia/tentativa): {report['source_checks']['output_records_are_one_to_one']}",
        "",
        "## Recálculo das métricas propostas",
        "",
        "Os numeradores/denominadores abaixo são exclusivamente uma checagem aritmética do arquivo de propostas; não são resultados aprovados.",
        "",
        "| Recorte | TP | FP | FN | critérios pareados/esperados | regras cobertas/esperadas | critérios sustentados/gerados | afirmações sem suporte/listadas |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for label, key in (("11 respostas", "all_valid"), ("5 pares completos", "complete_pairs")):
        row = totals[key]
        lines.append(
            f"| {label} | {row['tp']} | {row['fp']} | {row['fn']} | {row['criteria_match']}/{row['criteria_expected']} | {row['rules_covered']}/{row['rules_expected']} | {row['supported']}/{row['criteria_generated']} | {row['unsupported']}/{row['facts']} |"
        )
    lines.extend(["", "## Schema vigente e limites", ""])
    lines.extend(f"- {warning}" for warning in report["warnings"])
    if report["errors"]:
        lines.extend(["", "## Erros estruturais", ""])
        lines.extend(f"- {error}" for error in report["errors"])
    else:
        lines.extend(["", "## Erros estruturais", "", "Nenhum erro de identidade/partição/contagem aritmética foi encontrado."])
    lines.extend(["", "## Pontos para validação humana item a item", "", "Estas são observações assistidas para orientar a leitura; não são correções aprovadas nem decisões humanas.", ""])
    for item in report["human_review_focus"]:
        lines.append(
            f"- `{item['blind_response_id']}-{item['generated_id']}` — {item['observation']}"
        )
    lines.extend(
        [
            "",
            "## Métricas operacionais",
            "",
            "Permanecem nos exports originais do experimento e não foram recalculadas ou substituídas por estas propostas.",
            "",
            "## Próximo gate",
            "",
            "O adendo metodológico pós-coleta foi aprovado. Ainda falta validação humana individual das decisões propostas; nenhuma comparação semântica ou métrica é oficial e o mapeamento interno não deve ser aberto.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output-dir", type=Path, default=Path("research/evaluation/reviews") / EXPERIMENT_ID)
    parser.add_argument("--prepare-forms", action="store_true")
    args = parser.parse_args()
    report = audit_package(args.package, args.root.resolve())
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "proposal-audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (args.output_dir / "proposal-audit.md").write_text(render_report(report), encoding="utf-8")
    if args.prepare_forms:
        build_human_forms(args.package, args.output_dir / "human-approval")
    print(json.dumps({"status": report["status"], "errors": report["errors"], "output_dir": str(args.output_dir)}, ensure_ascii=False))
    if report["errors"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
