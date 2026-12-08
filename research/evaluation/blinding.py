from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from research.dataset_validation import ReferenceAnnotation, StorySample
from research.experiments.models import ExecutionRecord


def _json_line(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n"


def _write_new(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise FileExistsError(f"Refusing to overwrite blind evaluation material: {path}")
    path.write_text(content, encoding="utf-8")


def _blank_response_form(blind_id: str) -> dict[str, Any]:
    return {
        "blind_response_id": blind_id,
        "review_status": "pending",
        "reviewer_ref": None,
        "issue_matches": [],
        "unmatched_generated_issue_ids": [],
        "unmatched_expected_issue_ids": [],
        "criterion_matches": [],
        "unmatched_generated_criterion_ids": [],
        "unmatched_expected_criterion_ids": [],
        "rule_coverage": [],
        "criterion_support": [],
        "factual_claims_reviewed": None,
        "unsupported_factual_claims": None,
    }


def _blank_pair_form(pair_id: str, left_id: str, right_id: str) -> dict[str, Any]:
    return {
        "comparison_id": pair_id,
        "left_response_id": left_id,
        "right_response_id": right_id,
        "review_status": "pending",
        "reviewer_ref": None,
        "issue_equivalence": None,
        "criterion_equivalence": None,
        "risk_equivalence": None,
        "question_equivalence": None,
        "overall_semantic_equivalence": None,
        "observed_differences": [],
        "rationale": None,
    }


def _latest_completed_by_pair(
    records: list[ExecutionRecord],
) -> dict[tuple[str, str], ExecutionRecord]:
    latest: dict[tuple[str, str], ExecutionRecord] = {}
    for record in records:
        if record.is_fake or record.status != "completed" or record.output is None:
            continue
        key = (record.sample_id, record.strategy)
        current = latest.get(key)
        if current is None or (record.finished_at or record.started_at) >= (
            current.finished_at or current.started_at
        ):
            latest[key] = record
    return latest


def write_blind_package(
    experiment_id: str,
    records: list[ExecutionRecord],
    samples: dict[str, StorySample],
    references: dict[str, ReferenceAnnotation],
    destination: Path,
    internal_mapping_path: Path,
) -> dict[str, Any]:
    """Write blind response and pair-review material plus a separate internal map."""
    valid = [
        record
        for record in records
        if not record.is_fake and record.status == "completed" and record.output is not None
    ]
    if not valid:
        raise ValueError("No completed real responses are eligible for blind evaluation.")
    if any(
        record.sample_id not in samples or record.sample_id not in references for record in valid
    ):
        raise ValueError(
            "Every completed response must resolve to a B02 evaluation sample and reference."
        )
    if destination.exists() or internal_mapping_path.exists():
        raise FileExistsError(
            "Blind package or internal mapping already exists; refusing overwrite."
        )

    digest_order = sorted(
        valid,
        key=lambda record: hashlib.sha256(
            f"{experiment_id}:{record.attempt_id}".encode()
        ).hexdigest(),
    )
    response_ids = {
        record.attempt_id: f"B10-R{index:03d}" for index, record in enumerate(digest_order, start=1)
    }
    responses = []
    internal_responses = []
    for record in digest_order:
        sample = samples[record.sample_id]
        reference = references[record.sample_id]
        blind_id = response_ids[record.attempt_id]
        responses.append(
            {
                "blind_response_id": blind_id,
                "input": {
                    "title": sample.title,
                    "story": sample.story,
                    "context": sample.context,
                    "confirmed_rules": [
                        item.model_dump(mode="json") for item in sample.confirmed_rules
                    ],
                    "confirmed_answers": [
                        item.model_dump(mode="json") for item in sample.confirmed_answers
                    ],
                    "locale": sample.locale,
                },
                "reference": reference.model_dump(mode="json"),
                "generated_output": record.output,
            }
        )
        internal_responses.append(
            {
                "blind_response_id": blind_id,
                "attempt_id": record.attempt_id,
                "sample_id": record.sample_id,
                "strategy": record.strategy,
            }
        )

    latest_by_pair = _latest_completed_by_pair(records)
    by_sample: dict[str, dict[str, ExecutionRecord]] = defaultdict(dict)
    for (sample_id, strategy), record in latest_by_pair.items():
        by_sample[sample_id][strategy] = record

    pairs = []
    internal_pairs = []
    for sample_id in sorted(by_sample):
        strategies = by_sample[sample_id]
        if set(strategies) != {"ZERO_SHOT", "FEW_SHOT"}:
            continue
        zero = strategies["ZERO_SHOT"]
        few = strategies["FEW_SHOT"]
        orientation = hashlib.sha256(f"{experiment_id}:{sample_id}:side".encode()).digest()[0] % 2
        left, right = (zero, few) if orientation == 0 else (few, zero)
        pair_id = f"B10-P{len(pairs) + 1:03d}"
        left_id = response_ids[left.attempt_id]
        right_id = response_ids[right.attempt_id]
        pairs.append(
            {
                "comparison_id": pair_id,
                "left_response_id": left_id,
                "right_response_id": right_id,
            }
        )
        internal_pairs.append(
            {
                "comparison_id": pair_id,
                "sample_id": sample_id,
                "left_response_id": left_id,
                "left_strategy": left.strategy,
                "right_response_id": right_id,
                "right_strategy": right.strategy,
            }
        )

    forms_dir = destination / "forms"
    destination.mkdir(parents=True, exist_ok=False)
    forms_dir.mkdir()
    _write_new(
        destination / "packet.json",
        json.dumps(
            {
                "title": "Pacote cego de avaliação semântica ReqAI",
                "instructions": (
                    "Avalie cada resposta contra a referência congelada B02. O pacote não contém "
                    "estratégia, IDs de tentativa ou metadados operacionais. "
                    "Não altere a referência."
                ),
                "responses": responses,
            },
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        + "\n",
    )
    _write_new(
        destination / "pairs.jsonl",
        "".join(_json_line(pair) for pair in pairs),
    )
    for reviewer in ("reviewer-1", "reviewer-2"):
        _write_new(
            forms_dir / f"{reviewer}.jsonl",
            "".join(
                _json_line(_blank_response_form(response_ids[item.attempt_id]))
                for item in digest_order
            ),
        )
        _write_new(
            forms_dir / f"{reviewer}-pairs.jsonl",
            "".join(
                _json_line(
                    _blank_pair_form(
                        pair["comparison_id"],
                        pair["left_response_id"],
                        pair["right_response_id"],
                    )
                )
                for pair in pairs
            ),
        )

    _write_new(
        destination / "README.md",
        "# Material de avaliação cega\n\n"
        "`packet.json` reúne respostas concluídas, contexto sintético e referência B02. "
        "Não inclui estratégia, ID da execução ou latência. `pairs.jsonl` liga as respostas "
        "dos cinco pares completos por IDs cegos; a posição esquerda/direita foi embaralhada "
        "de forma determinística.\n\n"
        "Cada avaliador deve trabalhar apenas em seu próprio `forms/reviewer-*.jsonl` e "
        "`forms/reviewer-*-pairs.jsonl`. Os campos começam vazios e `review_status` permanece "
        "`pending`; não há avaliação ou métrica preenchida. Para as avaliações individuais, "
        "registre matches um-a-um, itens não pareados, cobertura de regras, sustentação de "
        "critérios e contagens de afirmações factuais. Para os pares, compare os quatro blocos "
        "e registre justificativas. Use referências pseudônimas, sem nomes ou e-mails.\n\n"
        "O arquivo de correspondência interna fica fora deste diretório em "
        "`research/evaluation/internal/` "
        "e não deve ser entregue aos avaliadores antes do encerramento da revisão cega.\n",
    )

    internal_mapping_path.parent.mkdir(parents=True, exist_ok=True)
    _write_new(
        internal_mapping_path,
        json.dumps(
            {
                "experiment_id": experiment_id,
                "responses": internal_responses,
                "pairs": internal_pairs,
            },
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        + "\n",
    )
    return {
        "eligible_response_count": len(responses),
        "complete_pair_count": len(pairs),
        "blind_package_dir": str(destination),
        "internal_mapping_path": str(internal_mapping_path),
    }
