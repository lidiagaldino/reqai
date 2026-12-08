"""Validate, bind and convert the B12 single-reviewer assisted workflow.

Validation and proposal-set generation are blind. The internal mapping is read
only by ``convert`` and only after the consolidated human approval gate passes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from research.evaluation.assisted_models import (
    AssistedEvaluationAnnotation,
    AssistedPairAssessment,
    AssistedPairForm,
    AssistedResponseForm,
    ConsolidatedApproval,
    ConsolidatedApprovalV2,
    CoverageQualification,
    FactualClaimProposal,
    TechnicalDecision,
    TechnicalReviewSet,
    TechnicalReviewSetV2,
    write_schemas,
)
from research.evaluation.models import (
    AdditionalFindingReview,
    CriterionSupportDecision,
    RuleCoverageDecision,
    SemanticMatch,
)

EXPERIMENT_ID = "b10-pilot-b021-20261206"
METHOD_VERSION = "b12-assisted-semantic-review-v0.1"
REVIEW_DIR = Path("research/evaluation/reviews") / EXPERIMENT_ID
BLIND_DIR = Path("research/evaluation/blind") / EXPERIMENT_ID
PACKAGE = Path("research/evaluation/packages/reqai-avaliacao-assistida.zip")
RESPONSE_FORMS = Path("human-approval/response-review-forms.jsonl")
PAIR_FORMS = Path("human-approval/pair-review-forms.jsonl")
TECHNICAL_SET_V1 = "technical-review-set-v1.json"
TECHNICAL_HASH_V1 = "technical-review-set-v1.sha256"
APPROVAL_FILE_V1 = "consolidated-approval-v1.json"
TECHNICAL_SET = "technical-review-set-v2.json"
TECHNICAL_HASH = "technical-review-set-v2.sha256"
APPROVAL_FILE = "consolidated-approval-v2.json"
APPROVAL_MARKDOWN = "consolidated-approval-v2.md"


def _jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _source_hashes(root: Path) -> dict[str, str]:
    sources = {
        "received_zip": PACKAGE,
        "blind_packet": BLIND_DIR / "packet.json",
        "blind_pairs": BLIND_DIR / "pairs.jsonl",
        "pending_response_forms": REVIEW_DIR / RESPONSE_FORMS,
        "pending_pair_forms": REVIEW_DIR / PAIR_FORMS,
        "frozen_manifest": Path("research/manifest.json"),
        "frozen_references": Path("research/annotations/references.jsonl"),
        "frozen_rubric_v1": Path("research/annotations/quality-rubric-v1.md"),
        "annotation_protocol": Path("research/annotations/annotation-protocol.md"),
        "experiment_protocol_v2_1": Path("docs/EXPERIMENT_PROTOCOL.md"),
        "method_addendum_v0_1": Path("docs/specs/B12-assisted-semantic-review-v0.1.md"),
        "approval_procedure_v1_0": Path("docs/specs/B12-assisted-review-tooling-v1.0.md"),
        "review_tool": Path("research/evaluation/assisted_review.py"),
        "review_models": Path("research/evaluation/assisted_models.py"),
        "review_set_schema": Path("research/evaluation/schemas/assisted-review-set-v1.schema.json"),
        "response_form_schema": Path("research/evaluation/schemas/assisted-response-review-v1.schema.json"),
        "pair_form_schema": Path("research/evaluation/schemas/assisted-pair-review-v1.schema.json"),
    }
    return {name: _digest((root / path).read_bytes()) for name, path in sources.items()}


def _source_hashes_v2(root: Path) -> dict[str, str]:
    sources = {
        "superseded_review_set_v1": REVIEW_DIR / TECHNICAL_SET_V1,
        "superseded_review_set_v1_sha256": REVIEW_DIR / TECHNICAL_HASH_V1,
        "superseded_consolidated_review_v1": REVIEW_DIR / "consolidated-review-decisions-v1.md",
        "received_zip": PACKAGE,
        "blind_packet": BLIND_DIR / "packet.json",
        "blind_pairs": BLIND_DIR / "pairs.jsonl",
        "pending_response_forms": REVIEW_DIR / RESPONSE_FORMS,
        "pending_pair_forms": REVIEW_DIR / PAIR_FORMS,
        "frozen_manifest": Path("research/manifest.json"),
        "frozen_references": Path("research/annotations/references.jsonl"),
        "frozen_rubric_v1": Path("research/annotations/quality-rubric-v1.md"),
        "annotation_protocol": Path("research/annotations/annotation-protocol.md"),
        "experiment_protocol_v2_1": Path("docs/EXPERIMENT_PROTOCOL.md"),
        "method_addendum_v0_1": Path("docs/specs/B12-assisted-semantic-review-v0.1.md"),
        "review_tooling_spec_v1_0": Path("docs/specs/B12-assisted-review-tooling-v1.0.md"),
        "decision_revision_spec_v2_0": Path("docs/specs/B12-assisted-review-decisions-v2.md"),
        "evaluation_readme": Path("research/evaluation/README.md"),
        "metric_implementation": Path("research/evaluation/metrics.py"),
        "review_tool": Path("research/evaluation/assisted_review.py"),
        "review_models": Path("research/evaluation/assisted_models.py"),
        "review_set_schema_v2": Path("research/evaluation/schemas/assisted-review-set-v2.schema.json"),
        "approval_schema_v2": Path("research/evaluation/schemas/assisted-approval-v2.schema.json"),
    }
    return {name: _digest((root / path).read_bytes()) for name, path in sources.items()}


def _canonical_bytes(model: Any) -> bytes:
    return (
        json.dumps(
            model.model_dump(mode="json"),
            ensure_ascii=False,
            sort_keys=True,
            indent=2,
        )
        + "\n"
    ).encode("utf-8")


def _form_decision_ref(response_id: str, group: str, index: int, item: dict[str, Any]) -> str:
    value = item["proposed_value"]
    if group in {"issue_matches", "criterion_matches"}:
        suffix = value["generated_id"]
    elif group in {"rule_coverage"}:
        suffix = value["expected_rule_id"]
    elif group == "criterion_support":
        suffix = value["generated_id"]
    elif group.startswith("unmatched_"):
        suffix = value
    elif group == "factual_claims":
        suffix = f"{index + 1:03d}"
    elif group == "additional_finding_reviews":
        suffix = value["generated_id"]
    else:
        suffix = f"{index + 1:03d}"
    return f"{response_id}/{group}/{suffix}"


def _source_refs_for_response(response_index: int) -> list[str]:
    return [
        f"packet.json#/responses/{response_index}/input",
        f"packet.json#/responses/{response_index}/reference",
        f"packet.json#/responses/{response_index}/generated_output",
    ]


def _source_refs_for_item(
    response_index: int,
    response_id: str,
    group: str,
    value: Any,
    item_index: int,
) -> list[str]:
    base = _source_refs_for_response(response_index)
    if group == "factual_claims":
        return [
            f"packet.json#/responses/{response_index}/generated_output",
            f"response-review-forms.jsonl#{response_id}/claim_proposals/{item_index + 1}",
            f"response-review-forms.jsonl#{response_id}/item_reviews/factual_claims/{item_index + 1}",
        ]
    if group in {"issue_matches", "criterion_matches"}:
        kind = "issues" if group == "issue_matches" else "criteria"
        return [
            f"packet.json#/responses/{response_index}/generated_output/{kind}/{value['generated_id']}",
            f"packet.json#/responses/{response_index}/reference/expected_{kind}/{value['expected_id']}",
        ]
    if group == "criterion_support":
        return [
            f"packet.json#/responses/{response_index}/generated_output/criteria/{value['generated_id']}",
            f"packet.json#/responses/{response_index}/input",
        ]
    if group == "rule_coverage":
        return [
            f"packet.json#/responses/{response_index}/reference/expected_rules/{value['expected_rule_id']}",
            *[
                f"packet.json#/responses/{response_index}/generated_output/criteria/{criterion_id}"
                for criterion_id in value.get("covered_by_generated_criteria", [])
            ],
        ]
    return base


def _technical_rationale(
    scope: str,
    kind: str,
    value: Any,
    source_refs: list[str],
) -> str:
    if kind == "rule_coverage":
        covered = value.get("covered_by_generated_criteria", [])
        if covered:
            return (
                "A recomendação de cobertura foi confrontada com a regra congelada e os IDs "
                f"de critérios indicados ({', '.join(covered)}); a cobertura é proposta, não "
                "uma decisão humana."
            )
        return (
            "A proposta não aponta critério que cubra esta regra. A ausência foi conferida "
            "na saída e permanece uma recomendação para aprovação humana."
        )
    if kind in {"factual_claims"}:
        supported = value.get("supported")
        return (
            f"Afirmação avaliada: {value.get('claim', '(texto ausente)')!r}. A proposta inicial "
            f"a classifica como {'sustentada' if supported else 'sem suporte'}; a checagem técnica "
            "usa a entrada congelada e a resposta cega indicadas em source_refs. O formulário não "
            "traz span/citação literal por afirmação, então a exaustividade e atomicidade da unidade "
            "continuam sujeitas à aprovação humana."
        )
    if kind in {"issue_matches", "criterion_matches"}:
        label = "achado" if kind == "issue_matches" else "critério"
        return (
            f"Pareamento proposto do {label} gerado {value['generated_id']} com a referência "
            f"{value['expected_id']} foi conferido estruturalmente e mantido; os dois textos estão "
            "referenciados em source_refs. A correspondência semântica continua sendo uma proposta "
            "assistida, não aprovação humana."
        )
    if kind.startswith("unmatched_"):
        return (
            f"O item não pareado {value} foi mantido sem correspondência após a conferência dos IDs "
            "e da partição gerado/referência; source_refs aponta os artefatos usados. A decisão "
            "semântica final permanece sujeita à aprovação humana."
        )
    if kind in {"criterion_support"}:
        supported = value.get("supported_or_labeled_as_hypothesis")
        return (
            f"O critério gerado {value.get('generated_id')} foi comparado com as condições, "
            "resultados e evidências da entrada; "
            f"a recomendação provisória é {'sustentada' if supported else 'não sustentada'}."
        )
    return (
        "A decisão foi revisada contra a resposta cega e a referência congelada pertinente; "
        "esta recomendação assistida ainda depende da aprovação humana consolidada."
    )


def _decision_record(
    *,
    item_ref: str,
    parent_id: str,
    scope: str,
    kind: str,
    provenance_value: Any,
    source_refs: list[str],
    recommendation: str = "retain",
    recommended_value: Any | None = None,
    rationale: str | None = None,
) -> dict[str, Any]:
    value = provenance_value if recommended_value is None else recommended_value
    return TechnicalDecision(
        item_ref=item_ref,
        parent_id=parent_id,
        scope=scope,
        decision_kind=kind,
        provenance="ai_assisted_proposal",
        original_value=provenance_value,
        recommended_value=value,
        recommendation=recommendation,
        rationale=rationale or _technical_rationale(scope, kind, value, source_refs),
        source_refs=source_refs,
    ).model_dump(mode="json")


def _response_overrides(response_id: str, group: str, suffix: str, original: Any) -> tuple[str, Any, str | None] | None:
    key = f"{response_id}/{group}/{suffix}"
    overrides: dict[str, tuple[str, Any, str]] = {
        "B10-R001/criterion_support/C2": (
            "revise",
            {"generated_id": "C2", "supported_or_labeled_as_hypothesis": False},
            (
                "A entrada diz que o pedido pode ser enviado até 30 dias; não especifica rejeição "
                "automática após o limite. O critério C2 transforma a fronteira em comportamento "
                "de bloqueio/rejeição não descrito."
            ),
        ),
        "B10-R001/factual_claims/003": (
            "revise",
            {"supported": False},
            (
                "A afirmação 'Envio após 30 dias é rejeitado' não é explicitada pela regra 'pode ser "
                "enviada até 30 dias'; a forma de recusa/impedimento não foi definida."
            ),
        ),
        "B10-R002/criterion_support/C3": (
            "revise",
            {"generated_id": "C3", "supported_or_labeled_as_hypothesis": False},
            (
                "R02-C3 trata a conclusão da instalação como gatilho suficiente para o sistema "
                "executar a ativação. A regra congelada diz que a ativação só pode ocorrer depois "
                "da conclusão; a solicitação de ativação no mesmo pedido não define automatismo "
                "nem o gatilho de execução."
            ),
        ),
        "B10-R009/criterion_support/C3": (
            "revise",
            {"generated_id": "C3", "supported_or_labeled_as_hypothesis": False},
            (
                "O critério afirma que o sistema rejeita/impede o envio depois de 30 dias. A entrada "
                "define a janela permitida, mas não especifica essa transição nem a resposta do sistema."
            ),
        ),
        "B10-R009/factual_claims/006": (
            "revise",
            {"supported": False},
            (
                "A rejeição após 30 dias é uma consequência plausível, mas não está afirmada como "
                "comportamento do sistema no texto congelado."
            ),
        ),
        "B10-R007/unmatched_generated_criterion_ids/C2": (
            "human_attention",
            original,
            (
                "A inserção na lista é o núcleo de B02-EVAL-003-C02, mas a resposta não explicita "
                "ordenação/posição e formula a entrada como automática. Recomendo manter sem match "
                "por conservadorismo; a usuária pode aprovar a exceção se considerar a ordenação "
                "uma inferência direta."
            ),
        ),
        "B10-R007/unmatched_expected_criterion_ids/B02-EVAL-003-C02": (
            "human_attention",
            original,
            (
                "A proposta mantém este critério de referência sem par porque C2 não declara que a "
                "pessoa entra no fim da lista. A equivalência pode ser aceita se a ordenação por "
                "instante de entrada implicar essa posição."
            ),
        ),
    }
    override = overrides.get(key)
    if override is None:
        return None
    recommendation, recommended_value, rationale = override
    if group == "factual_claims":
        recommended_value = {**original, **recommended_value}
    return recommendation, recommended_value, rationale


def _rule_coverage_revision(response_id: str, rule_id: str, original: Any) -> tuple[Any, str] | None:
    revisions: dict[tuple[str, str], tuple[list[str], str]] = {
        ("B10-R001", "B02-EVAL-004-R01"): (
            ["C1"],
            (
                "C1 apresenta valor, data, categoria e nota detalhada como pré-condições, cobrindo "
                "os dados/documento exigidos por R01."
            ),
        ),
        ("B10-R001", "B02-EVAL-004-R02"): (
            ["C1"],
            (
                "C1 representa um envio dentro da janela permitida. A fronteira inclusiva continua "
                "ausente no critério; a cobertura aqui significa que a regra é exercitada, não que "
                "todos os limites estão testados."
            ),
        ),
        ("B10-R001", "B02-EVAL-004-R04"): (
            ["C1"],
            (
                "C1 exercita a rota abaixo de R$ 500. A regra possui também a rota de R$ 500 ou mais, "
                "que esta resposta não cobre; a lista segue a convenção binária atual de ao menos um "
                "critério relacionado e esta cobertura é parcial."
            ),
        ),
        ("B10-R003", "B02-EVAL-002-R04"): (
            ["C1"],
            (
                "C1 cobre a faixa de R$ 10 a R$ 200; não separa os limites inclusivos em cenários "
                "dedicados, ao contrário dos critérios congelados de fronteira."
            ),
        ),
        ("B10-R004", "B02-EVAL-002-R04"): (
            ["C1"],
            (
                "C1 cobre a faixa de R$ 10 a R$ 200; não explicita os limites inclusivos em cenários "
                "dedicados."
            ),
        ),
        ("B10-R006", "B02-EVAL-005-R02"): (
            ["C1"],
            (
                "C1 inclui o saldo disponível exibido como estado de entrada da tela de pedido, "
                "representando R02."
            ),
        ),
        ("B10-R007", "B02-EVAL-003-R01"): (
            ["C1"],
            (
                "C1 inclui o intervalo de 1 a 15 de março de 2027, mas não nomeia o fuso horário "
                "de Brasília. A associação é parcial: o critério exercita o intervalo, sem tornar "
                "explícitas as fronteiras inclusivas nem o fuso exigido pela regra."
            ),
        ),
        ("B10-R007", "B02-EVAL-003-R02"): (
            ["C1"],
            "C1 exige pré-requisitos concluídos com nota final igual ou superior a 6,0.",
        ),
        ("B10-R008", "B02-EVAL-006-R06"): (
            ["C1"],
            "C1 vincula o pedido de ativação ao pedido de instalação, conforme a solicitação R06.",
        ),
        ("B10-R009", "B02-EVAL-004-R01"): (
            ["C1", "C2"],
            "C1/C2 exigem os campos e documentos para as duas faixas de valor.",
        ),
        ("B10-R009", "B02-EVAL-004-R02"): (
            ["C1", "C2"],
            (
                "C1/C2 restringem a condição positiva a despesa com menos de 30 dias; C3 acrescenta "
                "uma rejeição posterior sem suporte. A cobertura da janela é parcial e não confirma "
                "o tratamento do limite exato."
            ),
        ),
        ("B10-R010", "B02-EVAL-005-R02"): (
            ["C1"],
            "C1 inclui saldo disponível na tela antes do pedido.",
        ),
    }
    replacement = revisions.get((response_id, rule_id))
    if replacement is None:
        return None
    criteria, rationale = replacement
    updated = {**original, "covered_by_generated_criteria": criteria}
    if updated == original:
        return None
    return updated, rationale


def build_technical_set(root: Path) -> TechnicalReviewSet:
    review_dir = root / REVIEW_DIR / "human-approval"
    packet_path = root / BLIND_DIR / "packet.json"
    pair_packet_path = root / BLIND_DIR / "pairs.jsonl"
    response_forms = [
        AssistedResponseForm.model_validate(row)
        for row in _jsonl(review_dir / RESPONSE_FORMS.name)
    ]
    pair_forms = [AssistedPairForm.model_validate(row) for row in _jsonl(review_dir / PAIR_FORMS.name)]
    packet = json.loads(packet_path.read_text(encoding="utf-8"))
    response_indexes = {
        row["blind_response_id"]: index for index, row in enumerate(packet["responses"])
    }
    response_decisions: list[dict[str, Any]] = []

    for form in response_forms:
        response_id = form.blind_response_id
        refs = _source_refs_for_response(response_indexes[response_id])
        for group, items in form.item_reviews.model_dump(mode="json").items():
            for index, item in enumerate(items):
                original = item["proposed_value"]
                ref = _form_decision_ref(response_id, group, index, item)
                kind = group
                recommendation = "retain"
                recommended = original
                rationale = None
                if group == "rule_coverage":
                    rule_id = original["expected_rule_id"]
                    revision = _rule_coverage_revision(response_id, rule_id, original)
                    if revision is not None:
                        recommended, rationale = revision
                        recommendation = "revise"
                override = _response_overrides(response_id, group, ref.rsplit("/", 1)[-1], original)
                if override is not None:
                    recommendation, recommended, rationale = override
                response_decisions.append(
                    _decision_record(
                        item_ref=ref,
                        parent_id=response_id,
                        scope="response",
                        kind=kind,
                        provenance_value=original,
                        source_refs=_source_refs_for_item(
                            response_indexes[response_id], response_id, group, original, index
                        ),
                        recommendation=recommendation,
                        recommended_value=recommended,
                        rationale=rationale,
                    )
                )

    pair_rows = _jsonl(pair_packet_path)
    pair_indexes = {row["comparison_id"]: index for index, row in enumerate(pair_rows)}
    pair_decisions: list[dict[str, Any]] = []
    pair_rationales = _pair_rationales()
    for form in pair_forms:
        pair_id = form.comparison_id
        pindex = pair_indexes[pair_id]
        left_id, right_id = form.blind_response_ids
        left_index = response_indexes[left_id]
        right_index = response_indexes[right_id]
        refs = [
            f"pairs.jsonl#line={pindex + 1}",
            *_source_refs_for_response(left_index),
            *_source_refs_for_response(right_index),
        ]
        for kind, item in form.dimension_reviews.model_dump(mode="json").items():
            original = item["proposed_value"]
            ref = f"{pair_id}/{kind}"
            pair_decisions.append(
                _decision_record(
                    item_ref=ref,
                    parent_id=pair_id,
                    scope="pair",
                    kind=kind,
                    provenance_value=original,
                    source_refs=refs,
                    recommendation="retain",
                    rationale=pair_rationales[pair_id][kind],
                )
            )

    source_hashes = _source_hashes(root)
    return TechnicalReviewSet(
        schema_version="b12-assisted-review-set-v1.0",
        experiment_id=EXPERIMENT_ID,
        method_version=METHOD_VERSION,
        review_visibility="blind",
        provenance="ai_assisted_proposal",
        source_sha256=source_hashes,
        decisions=response_decisions + pair_decisions,
    )


def _coverage_qualifications() -> list[CoverageQualification]:
    notes = {
        "B10-R001/rule_coverage/B02-EVAL-004-R01": (
            "C1 inclui valor, data, categoria e nota detalhada, mas não explicita que a nota foi "
            "emitida para a empresa. A regra está representada, com esse requisito documental parcial."
        ),
        "B10-R001/rule_coverage/B02-EVAL-004-R02": (
            "C1 exercita a rota dentro do prazo (<30 dias), mas não testa o limite inclusivo exato "
            "de 30 dias."
        ),
        "B10-R001/rule_coverage/B02-EVAL-004-R04": (
            "C1 representa a faixa abaixo de R$ 500, mas não a sequência de aprovações para R$ 500 "
            "ou mais."
        ),
        "B10-R003/rule_coverage/B02-EVAL-002-R04": (
            "C1 representa a faixa permitida, mas não testa separadamente a inclusão exata de R$ 10 "
            "e R$ 200."
        ),
        "B10-R004/rule_coverage/B02-EVAL-002-R04": (
            "C1 representa a faixa permitida, mas não testa separadamente a inclusão exata de R$ 10 "
            "e R$ 200."
        ),
        "B10-R006/rule_coverage/B02-EVAL-005-R01": (
            "C1 encaminha o pedido para aprovação do gestor; não especifica o resultado da decisão "
            "de aprovação."
        ),
        "B10-R007/rule_coverage/B02-EVAL-003-R01": (
            "C1 representa o intervalo de datas, mas omite inclusividade explícita e o fuso de "
            "Brasília."
        ),
        "B10-R007/rule_coverage/B02-EVAL-003-R04": (
            "C1 e C2 representam matrícula com vaga e entrada em lista de espera disponível. Não "
            "representam a recusa quando a lista já tem dez posições; o automatismo da entrada em "
            "C2 também permanece uma ressalva de sustentação separada."
        ),
        "B10-R009/rule_coverage/B02-EVAL-004-R01": (
            "C1/C2 incluem os dados e nota detalhada, mas não explicitam que a nota foi emitida para "
            "a empresa."
        ),
        "B10-R009/rule_coverage/B02-EVAL-004-R02": (
            "C1/C2 exercitam despesas com menos de 30 dias e C3 a regra de prazo excedido; não há "
            "critério específico para testar o limite inclusivo exato de 30 dias."
        ),
        "B10-R010/rule_coverage/B02-EVAL-005-R01": (
            "C1 encaminha o pedido para aprovação do gestor, mas não cobre uma decisão final de "
            "aprovação. A regra está representada, não exaurida."
        ),
    }
    return [
        CoverageQualification(
            item_ref=item_ref,
            qualification="partial",
            rationale=rationale,
            provenance="ai_assisted_proposal",
        )
        for item_ref, rationale in notes.items()
    ]


def build_revised_technical_set(root: Path) -> TechnicalReviewSetV2:
    """Derive the blind v2 proposal from the immutable v1 review set."""
    review_dir = root / REVIEW_DIR
    old_path = review_dir / TECHNICAL_SET_V1
    old_hash_path = review_dir / TECHNICAL_HASH_V1
    old_approval_path = review_dir / APPROVAL_FILE_V1
    old_bytes = old_path.read_bytes()
    old_digest = _digest(old_bytes)
    saved_old_digest = old_hash_path.read_text(encoding="ascii").split()[0]
    if saved_old_digest != old_digest:
        raise ValueError("version 1 review-set hash does not match its checksum file")
    old_approval = ConsolidatedApproval.model_validate_json(
        old_approval_path.read_text(encoding="utf-8")
    )
    if old_approval.review_set_sha256 != old_digest:
        raise ValueError("version 1 approval register refers to a different hash")
    if old_approval.status != "pending_human_approval" or old_approval.decision != "pending":
        raise ValueError("cannot derive a revised proposal from an approved version 1 set")
    if old_approval.exceptions or old_approval.approved_by_ref or old_approval.approved_on:
        raise ValueError("version 1 pending register contains human decision data")
    base = TechnicalReviewSet.model_validate_json(old_bytes)

    overrides: dict[str, tuple[str, Any, str]] = {
        "B10-R001/criterion_support/C2": (
            "retain",
            None,
            (
                "A regra permite envio até 30 dias; após essa janela, o pedido está fora do prazo de negócio. "
                "A rejeição genérica no Then é a aplicação direta desse limite e não afirma uma transição "
                "formal de status distinta. Classificação proposta: sustentado."
            ),
        ),
        "B10-R001/factual_claims/003": (
            "retain",
            None,
            (
                "A frase sobre rejeição é sustentada como aplicação do limite de envio de até 30 dias: "
                "depois da janela a solicitação está fora da regra. Não se infere estado interno, código "
                "de falha ou fluxo formal adicional."
            ),
        ),
        "B10-R009/criterion_support/C3": (
            "retain",
            None,
            (
                "Consistente com R001-C2: enviar após 30 dias está fora da janela permitida, e a rejeição "
                "genérica é a consequência de negócio da tentativa inválida. O critério não afirma uma "
                "transição formal de status separada. Classificação proposta: sustentado."
            ),
        ),
        "B10-R009/factual_claims/006": (
            "retain",
            None,
            (
                "Consistente com R001/factual_claims/003: a rejeição genérica de uma solicitação fora da "
                "janela aplica o limite temporal de negócio; não implica um status interno não descrito."
            ),
        ),
        "B10-R007/unmatched_generated_criterion_ids/C2": (
            "revise",
            {"matched_expected_id": "B02-EVAL-003-C02"},
            (
                "Recomenda-se o match com B02-EVAL-003-C02 pelo núcleo semântico de entrada na lista de "
                "espera, de modo consistente com o match por núcleo de R003-C1. A correspondência não "
                "apaga as ressalvas: C2 não explicita a posição final e formula a inserção como automática; "
                "a sustentação permanece uma decisão separada."
            ),
        ),
        "B10-R007/unmatched_expected_criterion_ids/B02-EVAL-003-C02": (
            "revise",
            {"matched_generated_id": "C2"},
            (
                "Registro simétrico de C2 ↔ B02-EVAL-003-C02 pelo núcleo de entrada na lista de espera. "
                "A regra ordena a lista pelo instante de entrada, mas a ressalva sobre posição/entrada "
                "automática fica preservada; o match de núcleo não declara equivalência integral de cada cláusula."
            ),
        ),
        "B10-R007/rule_coverage/B02-EVAL-003-R04": (
            "revise",
            {
                "expected_rule_id": "B02-EVAL-003-R04",
                "covered_by_generated_criteria": ["C1", "C2"],
            },
            (
                "Atualização dependente do match C2 ↔ B02-EVAL-003-C02. C1 representa confirmação com vaga "
                "e C2 a entrada na lista quando há posições; a recusa quando a lista já está cheia não é "
                "representada. A cobertura é parcial e sua marcação binária significa presença de representação."
            ),
        ),
    }
    if set(overrides) != {
        "B10-R001/criterion_support/C2",
        "B10-R001/factual_claims/003",
        "B10-R009/criterion_support/C3",
        "B10-R009/factual_claims/006",
        "B10-R007/unmatched_generated_criterion_ids/C2",
        "B10-R007/unmatched_expected_criterion_ids/B02-EVAL-003-C02",
        "B10-R007/rule_coverage/B02-EVAL-003-R04",
    }:
        raise AssertionError("revision list changed unexpectedly")
    revised_decisions = []
    for item in base.decisions:
        override = overrides.get(item.item_ref)
        if override is None:
            revised_decisions.append(item)
            continue
        action, value, rationale = override
        recommended = item.original_value if value is None else value
        revised_decisions.append(
            item.model_copy(
                update={
                    "recommendation": action,
                    "recommended_value": recommended,
                    "rationale": rationale,
                }
            )
        )

    write_schemas(root / "research/evaluation/schemas")
    return TechnicalReviewSetV2(
        schema_version="b12-assisted-review-set-v2.0",
        experiment_id=EXPERIMENT_ID,
        method_version=METHOD_VERSION,
        review_visibility="blind",
        provenance="ai_assisted_proposal",
        supersedes_sha256=old_digest,
        revision_scope="six_requested_decision_changes_plus_pairing_dependency",
        coverage_interpretation="binary_presence_not_complete_scenario_coverage",
        coverage_qualifications=_coverage_qualifications(),
        source_sha256=_source_hashes_v2(root),
        decisions=revised_decisions,
    )


def _pair_rationales() -> dict[str, dict[str, str]]:
    return {
        "B10-P001": {
            "issue_equivalence": "R011 apresenta a ambiguidade temporal; R005 não apresenta issue. Equivalência falsa.",
            "criterion_equivalence": "R011 acrescenta revalidação na confirmação; R005 cobre empréstimo e limite, sem esse critério. Equivalência falsa.",
            "question_equivalence": "R011 pergunta o horário de expiração; R005 não apresenta pergunta. Equivalência falsa.",
            "risk_equivalence": "Ambos descrevem risco de corrida ao confirmar disponibilidade para o mesmo e-book. Equivalência verdadeira.",
            "overall_semantic_equivalence": "Os blocos de critérios/issues/perguntas diferem materialmente apesar do risco comum. Equivalência geral falsa.",
            "observed_differences": "Mantida a diferença proposta; a afirmação sobre indisponibilidade/mensagem sem suporte se refere ao conteúdo adicional de R011.",
        },
        "B10-P002": {
            "issue_equivalence": "Ambos apontam ausência do valor ou regra da taxa. Equivalência verdadeira.",
            "criterion_equivalence": "R003 posiciona exibição de taxa após pagamento aprovado; R004 não contém a exibição, além de explicitar vínculo ao cartão. Diferença material.",
            "question_equivalence": "Ambos perguntam o valor ou fórmula de cálculo da taxa. Equivalência verdadeira.",
            "risk_equivalence": "Ambos apontam divergência financeira/cobrança inesperada pela taxa indefinida. Equivalência verdadeira.",
            "overall_semantic_equivalence": "A diferença nos critérios é material; equivalência geral falsa.",
            "observed_differences": "Mantida; explicita o erro temporal de R003 e a omissão do vínculo em R003.",
        },
        "B10-P003": {
            "issue_equivalence": "R001 questiona detalhe/formato da nota; R009 não relata issue. Equivalência falsa.",
            "criterion_equivalence": "R009 cobre faixa acima de R$ 500 e duplicidade; R001 não. Equivalência falsa.",
            "question_equivalence": "R001 pergunta sobre formato/campos da nota; R009 não apresenta pergunta. Equivalência falsa.",
            "risk_equivalence": "Ambos associam atraso à aprovação por liderança/financeiro, embora as causas e escopos difiram. Equivalência verdadeira no conceito de risco.",
            "overall_semantic_equivalence": "Cobertura de critérios/issues/perguntas difere materialmente. Equivalência geral falsa.",
            "observed_differences": "Mantida, com observação de que R001 também contém rejeição pós-prazo sem suporte.",
        },
        "B10-P004": {
            "issue_equivalence": "Ambos identificam 'rapidamente' sem prazo objetivo. Equivalência verdadeira.",
            "criterion_equivalence": "Ambos mostram saldo e encaminham solicitação ao gestor. Equivalência verdadeira.",
            "question_equivalence": "Ambos perguntam pelo prazo máximo para a decisão do gestor. Equivalência verdadeira.",
            "risk_equivalence": "Ambos relacionam atraso do gestor à falta de SLA e à organização/frustração da pessoa. Equivalência verdadeira.",
            "overall_semantic_equivalence": "Os conceitos centrais das quatro dimensões são equivalentes; diferenças de redação não alteram o comportamento descrito.",
            "observed_differences": "Mantida; diferenças são de formulação e de consequência textual, sem mudança material identificada.",
        },
        "B10-P005": {
            "issue_equivalence": "Ambos identificam as duas contradições de prazo, hoje/48h e 24h/72h. Equivalência verdadeira.",
            "criterion_equivalence": "R008 condiciona ativação à instalação; R002 escolhe prazos conflitantes e propõe ativação automática após conclusão. Diferença material.",
            "question_equivalence": "R008 faz duas perguntas e R002 combina as mesmas decisões sobre os prazos. Equivalência verdadeira.",
            "risk_equivalence": "Ambos descrevem insatisfação/falha operacional causada pelos prazos em conflito. Equivalência verdadeira.",
            "overall_semantic_equivalence": "Os critérios diferem materialmente e R002 resolve o conflito sem base; equivalência geral falsa.",
            "observed_differences": "Mantida, especificando que as duas respostas incluem consequências de ativação não totalmente autorizadas pela entrada.",
        },
    }


def prepare_review_set(root: Path, review_dir: Path) -> tuple[Path, ...]:
    """Create immutable technical recommendations and pending approval register."""
    schema_dir = root / "research/evaluation/schemas"
    write_schemas(schema_dir)
    set_model = build_technical_set(root)
    set_path = review_dir / TECHNICAL_SET_V1
    hash_path = review_dir / TECHNICAL_HASH_V1
    approval_path = review_dir / APPROVAL_FILE_V1
    approval_md_path = review_dir / "consolidated-approval-v1.md"
    if any(path.exists() for path in (set_path, hash_path, approval_path, approval_md_path)):
        raise FileExistsError("Refusing to overwrite an existing technical review or approval file.")
    payload = _canonical_bytes(set_model)
    set_path.write_bytes(payload)
    digest = _digest(payload)
    hash_path.write_text(f"{digest}  {set_path.name}\n", encoding="ascii")
    approval = ConsolidatedApproval(
        schema_version="b12-assisted-approval-v1.0",
        experiment_id=EXPERIMENT_ID,
        method_version=METHOD_VERSION,
        review_set_sha256=digest,
        approval_scope="complete_review_set_with_itemized_exceptions",
        status="pending_human_approval",
        decision="pending",
    )
    approval_path.write_text(
        json.dumps(approval.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    _write_controversies(root, review_dir, digest)
    approval_md_path.write_text(_render_approval_document(digest, set_model), encoding="utf-8")
    claims_audit_path = review_dir / "factual-claims-audit.md"
    _write_factual_claim_audit(review_dir, set_model)
    return set_path, hash_path, approval_path, approval_md_path, claims_audit_path


def refresh_pending_review_set(root: Path, review_dir: Path) -> tuple[Path, ...]:
    """Refresh generated blind artifacts only while the approval gate is pending."""
    approval_path = review_dir / APPROVAL_FILE_V1
    approval = ConsolidatedApproval.model_validate_json(approval_path.read_text(encoding="utf-8"))
    if approval.status != "pending_human_approval" or approval.decision != "pending":
        raise ValueError("refusing to refresh technical proposals after human approval")
    if approval.exceptions or approval.approved_by_ref or approval.approved_on:
        raise ValueError("pending approval register contains human decision data")

    write_schemas(root / "research/evaluation/schemas")
    set_model = build_technical_set(root)
    payload = _canonical_bytes(set_model)
    digest = _digest(payload)
    set_path = review_dir / TECHNICAL_SET_V1
    hash_path = review_dir / TECHNICAL_HASH_V1
    set_path.write_bytes(payload)
    hash_path.write_text(f"{digest}  {set_path.name}\n", encoding="ascii")
    refreshed_approval = approval.model_copy(update={"review_set_sha256": digest})
    approval_path.write_text(
        json.dumps(refreshed_approval.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    _write_controversies(root, review_dir, digest)
    approval_md_path = review_dir / "consolidated-approval-v1.md"
    approval_md_path.write_text(_render_approval_document(digest, set_model), encoding="utf-8")
    claims_audit_path = review_dir / "factual-claims-audit.md"
    _write_factual_claim_audit(review_dir, set_model)
    return set_path, hash_path, approval_path, approval_md_path, claims_audit_path


def prepare_revision_v2(root: Path, review_dir: Path) -> tuple[Path, ...]:
    """Write an immutable v2 proposal set and a fresh pending approval register."""
    output_names = (
        TECHNICAL_SET,
        TECHNICAL_HASH,
        APPROVAL_FILE,
        APPROVAL_MARKDOWN,
        "consolidated-review-decisions-v2.md",
    )
    existing = [review_dir / name for name in output_names if (review_dir / name).exists()]
    if existing:
        raise FileExistsError(
            "Refusing to overwrite an existing v2 revision artifact: "
            + ", ".join(str(path) for path in existing)
        )
    review_set = build_revised_technical_set(root)
    payload = _canonical_bytes(review_set)
    digest = _digest(payload)
    set_path = review_dir / TECHNICAL_SET
    hash_path = review_dir / TECHNICAL_HASH
    approval_path = review_dir / APPROVAL_FILE
    approval_md_path = review_dir / APPROVAL_MARKDOWN
    decision_md_path = review_dir / "consolidated-review-decisions-v2.md"
    set_path.write_bytes(payload)
    hash_path.write_text(f"{digest}  {set_path.name}\n", encoding="ascii")
    approval = ConsolidatedApprovalV2(
        schema_version="b12-assisted-approval-v2.0",
        experiment_id=EXPERIMENT_ID,
        method_version=METHOD_VERSION,
        review_set_sha256=digest,
        approval_scope="complete_review_set_with_itemized_exceptions",
        status="pending_human_approval",
        decision="pending",
    )
    approval_path.write_text(
        json.dumps(approval.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    approval_md_path.write_text(
        _render_approval_document_v2(digest, review_set), encoding="utf-8"
    )
    decision_md_path.write_text(
        _render_revision_summary_v2(digest, review_set), encoding="utf-8"
    )
    return set_path, hash_path, approval_path, approval_md_path, decision_md_path


def _render_approval_document_v2(digest: str, review_set: TechnicalReviewSetV2) -> str:
    counts = {
        action: sum(item.recommendation == action for item in review_set.decisions)
        for action in ("retain", "revise", "reject", "human_attention")
    }
    return (
        "# Aprovação humana consolidada — B10/B12, conjunto v2\n\n"
        f"Experimento: `{EXPERIMENT_ID}`  \n"
        f"Método: `{METHOD_VERSION}` (aprovado após a coleta)  \n"
        f"Conjunto técnico cego: `{TECHNICAL_SET}`  \n"
        f"Substitui SHA-256 v1: `{review_set.supersedes_sha256}`  \n"
        f"SHA-256 para aprovação: `{digest}`\n\n"
        "## Estado\n\n"
        f"**PENDENTE — nenhuma aprovação humana de classificações foi registrada.** O registro "
        f"`{APPROVAL_FILE}` começa vazio. As alterações desta versão são recomendações técnicas "
        "preparadas a pedido da usuária; não são aprovação consolidada.\n\n"
        "## Escopo\n\n"
        "A aprovação única abrange os 307 itens do conjunto cego por este SHA-256. A v2 preserva "
        "os 307 `item_ref` e a proveniência `ai_assisted_proposal`; altera quatro valores de apoio "
        "factual, cria um match simétrico R007-C2/C02 em duas decisões e atualiza a cobertura "
        "dependente R007-R04.\n\n"
        f"- Recomendações: {counts['retain']} manter, {counts['revise']} revisar, "
        f"{counts['reject']} rejeitar, {counts['human_attention']} atenção humana explícita.\n"
        f"- Qualificações explícitas de cobertura parcial: {len(review_set.coverage_qualifications)}.\n"
        "- Cobertura binária continua significando presença de ao menos um critério associado; não "
        "significa cobertura completa de todos os ramos/cenários. Notas parciais não mudam o payload "
        "consumido por `metrics.py`.\n"
        "- As decisões da v1 permanecem preservadas para proveniência. Consulte "
        "`consolidated-review-decisions-v2.md` para as alterações e "
        "`consolidated-review-decisions-v1.md` para o contexto integral das controvérsias.\n\n"
        "## Como aprovar depois da validação humana\n\n"
        "Confirme explicitamente se aprova as 307 decisões da v2 e cite exatamente o SHA-256 acima. "
        "Se houver exceções, identifique cada `item_ref`, valor final e justificativa. Uma alteração "
        "de pareamento precisa preservar as duas referências simétricas. Registre pseudônimo/data e "
        "`approval_source: explicit_user_confirmation` somente após essa confirmação. O mapa interno "
        "e a conversão permanecem bloqueados enquanto o registro estiver pendente.\n\n"
        "A revisão assistida ocorreu após a coleta; não representa avaliações independentes, consenso "
        "ou adjudicação. Nenhuma chamada Gemini foi realizada e nenhum resultado/corpus foi alterado.\n"
    )


def _render_revision_summary_v2(digest: str, review_set: TechnicalReviewSetV2) -> str:
    changed_refs = {
        "B10-R001/criterion_support/C2",
        "B10-R001/factual_claims/003",
        "B10-R009/criterion_support/C3",
        "B10-R009/factual_claims/006",
        "B10-R007/unmatched_generated_criterion_ids/C2",
        "B10-R007/unmatched_expected_criterion_ids/B02-EVAL-003-C02",
        "B10-R007/rule_coverage/B02-EVAL-003-R04",
    }
    selected = [item for item in review_set.decisions if item.item_ref in changed_refs]
    previous_actions = {
        "B10-R001/criterion_support/C2": "revise → retain; classifica C2 como sustentado.",
        "B10-R001/factual_claims/003": "revise → retain; classifica a afirmação como sustentada.",
        "B10-R009/criterion_support/C3": "revise → retain; classifica C3 como sustentado.",
        "B10-R009/factual_claims/006": "revise → retain; classifica a afirmação como sustentada.",
        "B10-R007/unmatched_generated_criterion_ids/C2": "human_attention → revise; pareia C2 com B02-EVAL-003-C02.",
        "B10-R007/unmatched_expected_criterion_ids/B02-EVAL-003-C02": "human_attention → revise; registro simétrico do pareamento com C2.",
        "B10-R007/rule_coverage/B02-EVAL-003-R04": "retain → revise; inclui C1/C2 como representação parcial de R04.",
    }
    rows = [
        "# Revisão consolidada das decisões B10 — v2",
        "",
        f"Conjunto: `{TECHNICAL_SET}`; SHA-256 `{digest}`. Base v1: `{review_set.supersedes_sha256}`.",
        "",
        "Este adendo mantém os formulários e propostas originais. A revisão v2 aplica as seis exceções solicitadas e a atualização dependente da cobertura R007-R04. Todas as recomendações permanecem `ai_assisted_proposal` e aguardam aprovação humana consolidada.",
        "",
        "| Decisão | Alteração v1 → v2 | Valor recomendado na v2 | Justificativa resumida |",
        "|---|---|---|---|",
    ]
    for item in selected:
        value = json.dumps(item.recommended_value, ensure_ascii=False, sort_keys=True)
        rationale = item.rationale.replace("|", "&#124;").replace("\n", " ")
        rows.append(
            f"| `{item.item_ref}` | {previous_actions[item.item_ref]} | `{value}` | {rationale} |"
        )
    rows.extend(
        [
            "",
            "## Convenção de cobertura preservada",
            "",
            "A rubrica e a implementação existentes definem cobertura binária pela presença de ao menos um critério associado à regra. A v2 não muda essa métrica. O conjunto registra qualificações parciais em campo separado; elas identificam limites/ramos ainda não exercitados e não alteram numeradores nem denominadores.",
            "",
            "| Referência de cobertura | Qualificação parcial |",
            "|---|---|",
        ]
    )
    for item in review_set.coverage_qualifications:
        rows.append(f"| `{item.item_ref}` | {item.rationale} |")
    rows.extend(
        [
            "",
            "## Consistência técnica",
            "",
            "- R001-C2 e R009-C3 aplicam a mesma leitura do limite de 30 dias: envio fora da janela não é elegível; a rejeição genérica não afirma um estado formal adicional.",
            "- R002-C3 e R008-C1 permanecem não sustentados: instalação concluída é condição necessária, não gatilho suficiente de ativação automática.",
            "- R007-C2/C02 é pareado pelo núcleo de entrada na lista; a ressalva sobre automatismo e posição final permanece fora da equivalência integral e sustentação continua separada.",
            "- R003-C1 mantém o match pelo núcleo de crédito do saldo; a cláusula de exibição pós-pagamento continua ressalvada em sustentação.",
            "- Nenhuma alteração em `metrics.py`, nos gabaritos congelados, nos registros experimentais ou no status de aprovação.",
            "",
            "Para contexto integral das histórias, gabaritos e respostas Gemini das 18 controvérsias, consulte `consolidated-review-decisions-v1.md`; esse arquivo registra o estado anterior e não substitui os valores v2 hasheados.",
            "",
        ]
    )
    return "\n".join(rows)


def _render_approval_document(digest: str, review_set: TechnicalReviewSet) -> str:
    response_count = sum(item.scope == "response" for item in review_set.decisions)
    pair_count = sum(item.scope == "pair" for item in review_set.decisions)
    counts = {
        action: sum(item.recommendation == action for item in review_set.decisions)
        for action in ("retain", "revise", "reject", "human_attention")
    }
    claim_count = sum(item.decision_kind == "factual_claims" for item in review_set.decisions)
    return (
        "# Aprovação humana consolidada — B10/B12\n\n"
        f"Experimento: `{EXPERIMENT_ID}`  \n"
        f"Método: `{METHOD_VERSION}` (aprovado após a coleta)  \n"
        f"Conjunto técnico cego: `technical-review-set-v1.json`  \n"
        f"SHA-256: `{digest}`\n\n"
        "## Escopo da aprovação\n\n"
        "Este registro permite aprovar o conjunto inteiro em uma única decisão, ligado ao hash acima. "
        "Não exige 307 confirmações. A aprovação abrange as recomendações técnicas e valores finais "
        "dos 277 itens de resposta/afirmação e 30 dimensões/diferenças de pares. Exceções devem ser "
        "registradas individualmente com `item_ref`, valor final e justificativa. Um match criado a "
        "partir de itens não pareados exige exceções simétricas para o ID gerado e o esperado. Para "
        "alterar a segmentação factual, use uma exceção de inventário por resposta, sem combiná-la "
        "com exceções de afirmações individuais dessa mesma resposta. Os demais itens são "
        "aprovados como aparecem no conjunto hasheado.\n\n"
        "O conjunto tem proveniência `ai_assisted_proposal`; a revisão foi assistida por IA e ocorreu "
        "após a coleta. Uma aprovação consolidada não significa avaliações independentes, consenso ou "
        "adjudicação. A aprovação metodológica anterior não equivale a esta aprovação de classificações.\n\n"
        "## Estado atual\n\n"
        "**PENDENTE — nenhuma aprovação humana de classificações foi registrada.** Os campos de "
        "aprovação em `consolidated-approval-v1.json` permanecem vazios. O hash apenas identifica o "
        "conjunto revisado e não representa aprovação.\n\n"
        "## Conteúdo revisado\n\n"
        f"- Decisões totais: {len(review_set.decisions)} ({response_count} de resposta e "
        f"{pair_count} de par).\n"
        f"- Recomendações técnicas: {counts['retain']} manter, {counts['revise']} revisar, "
        f"{counts['reject']} rejeitar e {counts['human_attention']} requerem atenção explícita.\n"
        f"- Inventário factual proposto: {claim_count} afirmações; atomicidade e exaustividade "
        "continuam pendentes de validação humana. Consulte `factual-claims-audit.md`.\n"
        "- Pontos controversos com texto original, resposta Gemini, classificação e justificativa: "
        "`controversial-points.md`.\n"
        "- Proveniência, fontes congeladas e referências cegas por item: `technical-review-set-v1.json`.\n\n"
        "## Como registrar a decisão quando houver confirmação explícita\n\n"
        "Para aprovar em conjunto, confirme explicitamente que aprova as 307 decisões deste "
        "experimento e cite o SHA-256 acima. Para exceções, liste cada `item_ref`, valor final e "
        "justificativa na mesma confirmação; não é preciso confirmar os demais itens um por um.\n\n"
        "1. Escolha `approve_all` ou `approve_with_exceptions` no registro JSON.\n"
        "2. Mantenha `review_set_sha256` exatamente igual ao hash acima.\n"
        "3. Para alterar o valor de uma decisão, use o `item_ref` do conjunto e justifique. Para "
        "resegmentar fatos, use `B10-Rxxx/factual_claims/inventory` com a lista final completa daquela "
        "resposta. Não altere o conjunto hasheado.\n"
        "4. Registre `approval_source: explicit_user_confirmation`, pseudônimo do revisor e data somente "
        "após confirmação humana explícita.\n"
        "5. A conversão e revelação do mapa continuam bloqueadas até esse registro validado.\n\n"
        "Nenhum campo foi preenchido em nome da usuária.\n"
    )


def _write_factual_claim_audit(review_dir: Path, review_set: TechnicalReviewSet) -> None:
    forms = {
        row["blind_response_id"]: row
        for row in _jsonl(review_dir / "human-approval" / RESPONSE_FORMS.name)
    }
    decisions = {
        item.item_ref: item
        for item in review_set.decisions
        if item.decision_kind == "factual_claims"
    }
    composite_candidates = {
        "B10-R001/factual_claims/004": (
            "combina exigência de nota detalhada com ausências de formato e de campos mínimos",
        ),
        "B10-R003/factual_claims/004": (
            "combina saldo inalterado e mensagem de recusa como dois resultados verificáveis",
        ),
        "B10-R005/factual_claims/006": (
            "combina bloqueio de empréstimo e aviso ao atingir o limite",
        ),
        "B10-R011/factual_claims/006": (
            "combina impedimento do empréstimo e exibição do aviso de limite",
        ),
    }
    lines = [
        "# Auditoria técnica do inventário factual — B10/B12",
        "",
        "**Estado:** proposta assistida cega; nenhum valor é aprovação humana ou resultado final.",
        "",
        "## Convenção versionada e verificação",
        "",
        ("O adendo B12 v0.1 define como unidade uma proposição atômica, única e verificável em relação "
        "à história/contexto congelados; citações repetidas, perguntas, recomendações, hipóteses e riscos "
        "explicitamente hipotéticos não devem aumentar o denominador. A ausência de uma regra pode contar "
        "quando for uma afirmação factual sobre o texto de entrada."),
        "",
        ("Os formulários contêm **93 linhas propostas** em 11 respostas, mas essas linhas são a contagem "
        "de itens produzidos no pacote, não uma comprovação de 93 unidades atômicas exaustivas. Os campos "
        "`response_json_path` e `evidence_or_reason` estão vazios nos formulários; a ligação disponível é "
        "ao objeto `generated_output` no packet e ao item da proposta. Portanto, a convenção está "
        "documentada, mas sua aplicação e a abrangência do inventário ainda precisam de validação humana."),
        "",
        "### Itens candidatos a resegmentação",
        "",
        ("Na leitura técnica, estes enunciados parecem combinar predicados que podem ser avaliados "
        "separadamente. Não foram divididos nesta proposta nem usados para calcular uma taxa:"),
        "",
    ]
    for item_ref, reasons in composite_candidates.items():
        decision = decisions[item_ref]
        claim = decision.original_value["claim"]
        lines.append(
            f"- `{item_ref}` — `{claim}`: {reasons[0]}. Se a revisora optar por dividir, use a exceção "
            f"de inventário `{decision.parent_id}/factual_claims/inventory` com a lista completa revisada."
        )
    lines.extend(
        [
            "",
            ("Exemplos adicionais devem ser confirmados durante a leitura integral abaixo. Uma alteração "
            "de inventário substitui todas as alegações daquela resposta e não pode coexistir com "
            "exceções item a item para os mesmos fatos."),
            "",
            "## Contagens propostas por resposta",
            "",
            "Estas são contagens de propostas visíveis no pacote e no conjunto técnico, não métricas do experimento:",
            "",
            "| Resposta cega | Itens propostos | Proposta sem suporte | Recomendação técnica sem suporte |",
            "|---|---:|---:|---:|",
        ]
    )
    for response_id in sorted(forms):
        rows = [item for item in decisions.values() if item.parent_id == response_id]
        original_unsupported = sum(not item.original_value["supported"] for item in rows)
        recommended_unsupported = sum(not item.recommended_value["supported"] for item in rows)
        lines.append(
            f"| {response_id} | {len(rows)} | {original_unsupported} | {recommended_unsupported} |"
        )
    lines.extend(["", "## Inventário completo das afirmações propostas", ""])
    for response_id in sorted(forms):
        lines.extend([f"### {response_id}", ""])
        rows = sorted(
            (item for item in decisions.values() if item.parent_id == response_id),
            key=lambda item: item.item_ref,
        )
        for item in rows:
            claim = item.original_value
            recommendation = item.recommended_value
            status = "sustentada" if recommendation["supported"] else "sem suporte"
            note = (
                "; recomendação técnica altera a proposta"
                if item.original_value["supported"] != recommendation["supported"]
                else ""
            )
            lines.append(
                f"- `{item.item_ref.rsplit('/', 1)[-1]}` — `{claim['claim']}`; proposta "
                f"`{str(claim['supported']).lower()}`; recomendação `{status}`{note}. "
                f"Justificativa técnica registrada no conjunto: {item.rationale} "
                f"Fontes: {', '.join(item.source_refs)}."
            )
        lines.append("")
    lines.extend(
        [
            "## Uso para aprovação",
            "",
            ("A aprovação consolidada pode confirmar este inventário inteiro. Se a revisora validar a "
            "quantidade/segmentação proposta, nenhuma exceção é necessária. Se ajustar a unidade de "
            "contagem em uma resposta, a exceção de inventário deve conter a lista completa e sua "
            "justificativa; métricas futuras usarão apenas a lista aprovada. A proposta original e o hash "
            "continuam preservados."),
            "",
            ("A soma de itens por resposta e as marcações sem suporte são contagens descritivas das "
            "propostas; não devem ser publicadas como precisão, recall ou taxa de alucinação sem "
            "aprovação humana do inventário e das classificações."),
        ]
    )
    (review_dir / "factual-claims-audit.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_controversies(root: Path, review_dir: Path, digest: str) -> None:
    packet = json.loads((root / BLIND_DIR / "packet.json").read_text(encoding="utf-8"))
    responses = {row["blind_response_id"]: row for row in packet["responses"]}
    claims = {
        row["blind_response_id"]: row
        for row in _jsonl(root / REVIEW_DIR / "human-approval" / RESPONSE_FORMS.name)
    }

    def criterion_text(response_id: str, criterion_id: str) -> str:
        output = responses[response_id]["generated_output"]
        criterion = next(item for item in output["criteria"] if item["id"] == criterion_id)
        return (
            f"**Gemini {criterion_id} — {criterion['title']}**\n\n"
            f"- Given: {'; '.join(criterion['given'])}\n"
            f"- When: {criterion['when']}\n"
            f"- Then: {'; '.join(criterion['then'])}\n"
        )

    rows = [
        ("B10-R001", "C2", 3),
        ("B10-R002", "C3", 9),
        ("B10-R009", "C3", 6),
        ("B10-R003", "C1", 7),
        ("B10-R007", "C2", 8),
        ("B10-R008", "C1", 7),
        ("B10-R011", "C1", 5),
        ("B10-R011", "C3", 9),
    ]
    technical_set = build_technical_set(root)
    decisions_by_ref = {item.item_ref: item for item in technical_set.decisions}
    text = [
        "# Pontos controversos — análise técnica cega",
        "",
        f"Conjunto técnico: SHA-256 `{digest}`. Proveniência das classificações: `ai_assisted_proposal`.",
        "Esta análise é uma recomendação assistida, não aprovação humana. IDs são cegos; não há estratégia, tentativa ou categoria neste documento.",
        "",
        "Convenção para os casos abaixo: a sustentação é julgada contra a história/contexto congelados; o match semântico pode continuar válido mesmo que o critério acrescente cláusula não sustentada.",
    ]
    for response_id, criterion_id, claim_number in rows:
        response = responses[response_id]
        form = claims[response_id]
        criterion = next(
            item for item in form["item_reviews"]["criterion_support"]
            if item["proposed_value"]["generated_id"] == criterion_id
        )
        proposed = criterion["proposed_value"]["supported_or_labeled_as_hypothesis"]
        match = next(
            (item for item in form["proposal"]["criterion_matches"] if item["generated_id"] == criterion_id),
            None,
        )
        match_text = (
            f"`{criterion_id}` → `{match['expected_id']}`"
            if match
            else f"`{criterion_id}` permanece sem par proposto"
        )
        claim = form["claim_proposals"][claim_number - 1]
        claim_technical = decisions_by_ref[f"{response_id}/factual_claims/{claim_number:03d}"]
        context = response["input"]["context"]
        text.extend(
            [
                "",
                f"## {response_id} / {criterion_id}",
                "",
                f"**História original:** {response['input']['story']}",
                "",
                f"**Contexto original:** {context}",
                "",
                criterion_text(response_id, criterion_id),
                f"**Classificação original proposta:** `supported_or_labeled_as_hypothesis={str(proposed).lower()}` (`ai_assisted_proposal`).",
                f"**Match proposto:** {match_text}.",
            ]
        )
        if response_id in {"B10-R001", "B10-R009"}:
            recommendation = "false — revise a proposta; preservar o critério como FP/sem suporte se a usuária aprovar o conjunto sem exceção."
            rationale = (
                "A cláusula 'pode ser enviada até 30 dias' fixa a janela permitida, mas não declara "
                "que o sistema rejeita automaticamente fora dela nem define o resultado do bloqueio. "
                "O critério adiciona esse comportamento. A ausência do limite no gabarito não autoriza "
                "transformar a regra em rejeição explícita."
            )
            related_claim = (
                "A afirmação factual sobre rejeição após 30 dias também é recomendada como sem suporte."
            )
        elif response_id == "B10-R002":
            recommendation = "false — revisar a proposta de sustentação; a conclusão da instalação é condição necessária, mas não está descrita como gatilho automático de ativação."
            rationale = (
                "A história pede solicitar ativação junto ao pedido de instalação, e o contexto só "
                "autoriza a ativação depois que a instalação termina. A resposta Gemini transforma "
                "essa condição temporal em execução automática quando o status é processado. O texto "
                "congelado não define esse gatilho nem dispensa uma ação/autorização adicional."
            )
            related_claim = "A afirmação factual de que o sistema efetua ativação ao concluir a instalação também permanece sem suporte."
        elif response_id == "B10-R003":
            recommendation = "false — manter a proposta de não sustentação. O match do núcleo com B02-EVAL-002-C02 permanece."
            rationale = (
                "O critério conserva o crédito exato após pagamento aprovado, que corresponde ao núcleo "
                "de C02, mas também coloca a exibição do valor/taxa no resultado posterior ao pagamento. "
                "A entrada exige a exibição antes da confirmação. Match e sustentação são decisões separadas."
            )
            related_claim = "A alegação de exibição após pagamento permanece sem suporte."
        elif response_id == "B10-R007":
            recommendation = "false — manter como não sustentado; manter o match pendente de decisão consolidada."
            rationale = (
                "O contexto diz que a pessoa 'pode entrar' na lista, mas a saída enuncia inserção no ato "
                "da solicitação e não apresenta a escolha/consentimento nem a posição no fim da fila. "
                "A referência B02-EVAL-003-C02 inclui adição ao fim; aceitar o match depende de considerar "
                "a ordenação por instante de entrada suficiente para implicar essa posição."
            )
            related_claim = "A afirmação 'inserção automática' permanece sem suporte; a existência da lista está sustentada."
        elif response_id == "B10-R008":
            recommendation = "false — manter a proposta de não sustentação."
            rationale = (
                "A condição 'só pode ser ativada depois da conclusão' define um requisito necessário, "
                "não que o sistema ative automaticamente a unidade quando processa o status de instalação."
            )
            related_claim = "A alegação de ativação automática ao processar status continua sem suporte."
        else:
            recommendation = "false — manter a proposta de não sustentação. C1/C2 continuam avaliados separadamente."
            rationale = (
                "A entrada requer revalidar a disponibilidade; não afirma política de indisponibilidade global "
                "após empréstimo nem especifica mensagem de indisponibilidade. C1 acrescenta a primeira "
                "afirmação; C3 acrescenta a mensagem."
            )
            related_claim = "Indisponibilidade global e mensagem específica continuam propostas sem suporte."
        text.extend(
            [
                f"**Recomendação técnica:** `{recommendation}`",
                f"**Justificativa:** {rationale}",
                (
                    f"**Afirmação factual relacionada (item {claim_number:03d}):** "
                    f"`{claim['claim']}`; proposta `{str(claim['supported']).lower()}`; "
                    f"recomendação técnica `{str(claim_technical.recommended_value['supported']).lower()}`. "
                    f"{related_claim}"
                ),
                "**Aprovação humana:** pendente; a recomendação não é uma decisão da usuária.",
            ]
        )
    path = review_dir / "controversial-points.md"
    path.write_text("\n".join(text) + "\n", encoding="utf-8")


def _validate_revision_delta(
    root: Path,
    review_dir: Path,
    revised: TechnicalReviewSetV2,
) -> None:
    old_path = review_dir / TECHNICAL_SET_V1
    old_bytes = old_path.read_bytes()
    old_digest = _digest(old_bytes)
    if revised.supersedes_sha256 != old_digest:
        raise ValueError("v2 does not supersede the preserved v1 review set")
    old_saved_digest = (review_dir / TECHNICAL_HASH_V1).read_text(encoding="ascii").split()[0]
    if old_digest != old_saved_digest:
        raise ValueError("preserved v1 review set hash does not match its checksum file")
    old_approval = ConsolidatedApproval.model_validate_json(
        (review_dir / APPROVAL_FILE_V1).read_text(encoding="utf-8")
    )
    if (
        old_approval.review_set_sha256 != old_digest
        or old_approval.status != "pending_human_approval"
        or old_approval.decision != "pending"
    ):
        raise ValueError("v2 lineage must originate from an unchanged pending v1 proposal")
    previous = TechnicalReviewSet.model_validate_json(old_bytes)
    old = {item.item_ref: item for item in previous.decisions}
    new = {item.item_ref: item for item in revised.decisions}
    if set(old) != set(new):
        raise ValueError("v2 must preserve all v1 decision refs and cardinality")
    expected_changes = {
        "B10-R001/criterion_support/C2",
        "B10-R001/factual_claims/003",
        "B10-R009/criterion_support/C3",
        "B10-R009/factual_claims/006",
        "B10-R007/unmatched_generated_criterion_ids/C2",
        "B10-R007/unmatched_expected_criterion_ids/B02-EVAL-003-C02",
        "B10-R007/rule_coverage/B02-EVAL-003-R04",
    }
    actual_changes = set()
    for ref, before in old.items():
        after = new[ref]
        if (
            before.original_value != after.original_value
            or before.source_refs != after.source_refs
            or before.scope != after.scope
            or before.parent_id != after.parent_id
            or before.decision_kind != after.decision_kind
            or before.provenance != after.provenance
        ):
            raise ValueError(f"v2 changed immutable proposal/source fields for {ref}")
        if (before.recommendation, before.recommended_value, before.rationale) != (
            after.recommendation,
            after.recommended_value,
            after.rationale,
        ):
            actual_changes.add(ref)
    if actual_changes != expected_changes:
        raise ValueError("v2 must contain exactly six requested decisions plus the R007-R04 dependency")

    for ref in (
        "B10-R001/criterion_support/C2",
        "B10-R001/factual_claims/003",
        "B10-R009/criterion_support/C3",
        "B10-R009/factual_claims/006",
    ):
        if new[ref].recommendation != "retain" or new[ref].recommended_value != new[ref].original_value:
            raise ValueError(f"v2 requested supported classification is inconsistent: {ref}")
    if (
        new["B10-R007/unmatched_generated_criterion_ids/C2"].recommended_value
        != {"matched_expected_id": "B02-EVAL-003-C02"}
        or new["B10-R007/unmatched_expected_criterion_ids/B02-EVAL-003-C02"].recommended_value
        != {"matched_generated_id": "C2"}
    ):
        raise ValueError("R007 C2/C02 match recommendations must be symmetric")
    dependent = new["B10-R007/rule_coverage/B02-EVAL-003-R04"]
    if (
        dependent.recommendation != "revise"
        or dependent.recommended_value
        != {"expected_rule_id": "B02-EVAL-003-R04", "covered_by_generated_criteria": ["C1", "C2"]}
    ):
        raise ValueError("R007-R04 must include the newly matched C2 as partial representation")
    counts = {
        action: sum(item.recommendation == action for item in revised.decisions)
        for action in ("retain", "revise", "reject", "human_attention")
    }
    if counts != {"retain": 292, "revise": 15, "reject": 0, "human_attention": 0}:
        raise ValueError("v2 recommendation totals are inconsistent with the requested revision")


def validate_review_dir(
    review_dir: Path,
    root: Path | None = None,
) -> tuple[TechnicalReviewSetV2, ConsolidatedApprovalV2, list[AssistedResponseForm], list[AssistedPairForm]]:
    root = root or Path.cwd()
    forms_dir = review_dir / "human-approval"
    response_forms = [
        AssistedResponseForm.model_validate(row)
        for row in _jsonl(forms_dir / RESPONSE_FORMS.name)
    ]
    pair_forms = [
        AssistedPairForm.model_validate(row)
        for row in _jsonl(forms_dir / PAIR_FORMS.name)
    ]
    if len(response_forms) != 11 or len(pair_forms) != 5:
        raise ValueError("expected 11 blinded response forms and five pair forms")
    set_path = review_dir / TECHNICAL_SET
    raw_set = set_path.read_bytes()
    technical_set = TechnicalReviewSetV2.model_validate_json(raw_set)
    actual_hash = _digest(raw_set)
    saved_hash = (review_dir / TECHNICAL_HASH).read_text(encoding="ascii").split()[0]
    if actual_hash != saved_hash:
        raise ValueError("technical review set SHA-256 does not match its checksum file")
    approval = ConsolidatedApprovalV2.model_validate_json(
        (review_dir / APPROVAL_FILE).read_text(encoding="utf-8")
    )
    if approval.review_set_sha256 != actual_hash:
        raise ValueError("approval register refers to a different technical review set hash")
    expected_sources = _source_hashes_v2(root)
    if technical_set.source_sha256 != expected_sources:
        raise ValueError("v2 technical review set source hashes do not match its frozen inputs")
    _validate_revision_delta(root, review_dir, technical_set)

    expected_values: dict[str, tuple[str, str, Any]] = {}
    for form in response_forms:
        for group, items in form.item_reviews.model_dump(mode="json").items():
            for index, item in enumerate(items):
                ref = _form_decision_ref(form.blind_response_id, group, index, item)
                expected_values[ref] = ("response", form.blind_response_id, item["proposed_value"])
    for form in pair_forms:
        for kind, item in form.dimension_reviews.model_dump(mode="json").items():
            ref = f"{form.comparison_id}/{kind}"
            expected_values[ref] = ("pair", form.comparison_id, item["proposed_value"])
    actual_values = {
        item.item_ref: (item.scope, item.parent_id, item.original_value)
        for item in technical_set.decisions
    }
    if actual_values != expected_values:
        raise ValueError("technical set decisions differ from the 307 pending form proposals")
    decisions_by_ref = {item.item_ref: item for item in technical_set.decisions}
    inventory_refs: set[str] = set()
    individual_claim_exceptions: set[str] = set()
    for exception in approval.exceptions:
        _validate_exception_value(
            exception.item_ref,
            exception.final_value,
            decisions_by_ref,
            response_forms,
        )
        inventory = re.fullmatch(r"(B10-R\d{3})/factual_claims/inventory", exception.item_ref)
        if inventory:
            inventory_refs.add(inventory.group(1))
        elif "/factual_claims/" in exception.item_ref:
            individual_claim_exceptions.add(exception.item_ref.split("/", 1)[0])
    if inventory_refs & individual_claim_exceptions:
        raise ValueError(
            "use either one factual inventory exception or individual claim exceptions per response"
        )
    expected_ids = {form.blind_response_id for form in response_forms}
    actual_response_ids = {
        item.parent_id for item in technical_set.decisions if item.scope == "response"
    }
    expected_pairs = {form.comparison_id for form in pair_forms}
    actual_pair_ids = {item.parent_id for item in technical_set.decisions if item.scope == "pair"}
    if expected_ids != actual_response_ids or expected_pairs != actual_pair_ids:
        raise ValueError("technical review set IDs do not match the blinded forms")
    for form in response_forms + pair_forms:
        if form.human_review.status != "pending_human_validation":
            raise ValueError("original human forms must remain pending; use the consolidated approval register")
    response_decisions = {
        item.item_ref: item for item in technical_set.decisions if item.scope == "response"
    }
    exception_map = {item.item_ref: item.final_value for item in approval.exceptions}
    for form in response_forms:
        _approved_response_values(form, response_decisions, exception_map)
        if form.blind_response_id in inventory_refs:
            inventory_ref = f"{form.blind_response_id}/factual_claims/inventory"
            _validate_exception_value(
                inventory_ref,
                next(item.final_value for item in approval.exceptions if item.item_ref == inventory_ref),
                response_decisions,
                response_forms,
            )
    for form in pair_forms:
        pair_values = {
            item.decision_kind: item.recommended_value
            for item in technical_set.decisions
            if item.parent_id == form.comparison_id
        }
        for exception in approval.exceptions:
            decision = decisions_by_ref.get(exception.item_ref)
            if decision and decision.parent_id == form.comparison_id:
                pair_values[decision.decision_kind] = exception.final_value
        required_pair_values = {
            "issue_equivalence",
            "criterion_equivalence",
            "question_equivalence",
            "risk_equivalence",
            "overall_semantic_equivalence",
            "observed_differences",
        }
        if set(pair_values) != required_pair_values:
            raise ValueError(f"{form.comparison_id}: incomplete pair assessment")
    return technical_set, approval, response_forms, pair_forms


def _effective_value(item: TechnicalDecision, exception_map: dict[str, Any]) -> Any:
    return exception_map.get(item.item_ref, item.recommended_value)


def _map_by_parent(items: list[TechnicalDecision], parent_id: str) -> dict[str, Any]:
    return {item.item_ref: item for item in items if item.parent_id == parent_id}


def _validate_exception_value(
    exception_ref: str,
    value: Any,
    decisions_by_ref: dict[str, TechnicalDecision],
    response_forms: list[AssistedResponseForm],
) -> None:
    inventory = re.fullmatch(r"(B10-R\d{3})/factual_claims/inventory", exception_ref)
    if inventory:
        if inventory.group(1) not in {form.blind_response_id for form in response_forms}:
            raise ValueError(f"factual claim inventory exception has unknown response: {exception_ref}")
        if not isinstance(value, list):
            raise ValueError("factual claim inventory exception must be a list")
        for claim in value:
            FactualClaimProposal.model_validate(claim)
        return

    decision = decisions_by_ref.get(exception_ref)
    if decision is None:
        raise ValueError(f"approval exception refers to an unknown technical decision: {exception_ref}")
    kind = decision.decision_kind
    if kind in {"issue_matches", "criterion_matches"}:
        SemanticMatch.model_validate(value)
    elif kind == "rule_coverage":
        RuleCoverageDecision.model_validate(value)
    elif kind == "criterion_support":
        CriterionSupportDecision.model_validate(value)
    elif kind == "factual_claims":
        FactualClaimProposal.model_validate(value)
    elif kind == "additional_finding_reviews":
        AdditionalFindingReview.model_validate(value)
    elif kind.startswith("unmatched_"):
        if isinstance(value, str):
            if not value:
                raise ValueError("unmatched IDs cannot be empty")
        elif isinstance(value, dict):
            expected_key = (
                "matched_expected_id"
                if kind.startswith("unmatched_generated_")
                else "matched_generated_id"
            )
            if set(value) != {expected_key} or not isinstance(value[expected_key], str):
                raise ValueError(
                    f"{kind} match exception must contain only {expected_key}"
                )
        else:
            raise ValueError("unmatched decision must remain an ID or become a match exception")
    elif kind == "observed_differences":
        if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
            raise ValueError("pair observed_differences must be a list of strings")
    elif kind.endswith("_equivalence"):
        if not isinstance(value, bool):
            raise ValueError("pair equivalence exceptions must be boolean")
    else:
        raise ValueError(f"unsupported approval exception decision kind: {kind}")


def _approved_response_values(
    form: AssistedResponseForm,
    response_decisions: dict[str, TechnicalDecision],
    exception_map: dict[str, Any],
) -> dict[str, list[Any]]:
    values: dict[str, list[Any]] = {}
    for group in form.item_reviews.__class__.model_fields:
        group_items = [
            item
            for item in response_decisions.values()
            if item.parent_id == form.blind_response_id and item.decision_kind == group
        ]
        group_values = [
            exception_map.get(item.item_ref, item.recommended_value)
            for item in group_items
        ]
        values[group] = group_values

    for type_name in ("issue", "criterion"):
        match_group = f"{type_name}_matches"
        unmatched_generated_group = f"unmatched_generated_{type_name}_ids"
        unmatched_expected_group = f"unmatched_expected_{type_name}_ids"
        matches = [SemanticMatch.model_validate(value) for value in values[match_group]]
        unmatched_generated: list[str] = []
        unmatched_expected: list[str] = []
        for item in [
            row
            for row in response_decisions.values()
            if row.parent_id == form.blind_response_id
            and row.decision_kind == unmatched_generated_group
        ]:
            value = exception_map.get(item.item_ref, item.recommended_value)
            if isinstance(value, dict):
                matches.append(
                    SemanticMatch(generated_id=item.original_value, expected_id=value["matched_expected_id"])
                )
            else:
                unmatched_generated.append(value)
        for item in [
            row
            for row in response_decisions.values()
            if row.parent_id == form.blind_response_id
            and row.decision_kind == unmatched_expected_group
        ]:
            value = exception_map.get(item.item_ref, item.recommended_value)
            if isinstance(value, dict):
                matches.append(
                    SemanticMatch(generated_id=value["matched_generated_id"], expected_id=item.original_value)
                )
            else:
                unmatched_expected.append(value)
        original_matches = getattr(form.proposal, match_group)
        generated_ids = {match.generated_id for match in original_matches} | {
            row.item_ref.rsplit("/", 1)[-1]
            for row in response_decisions.values()
            if row.parent_id == form.blind_response_id
            and row.decision_kind == unmatched_generated_group
        }
        expected_ids = {match.expected_id for match in original_matches} | {
            row.item_ref.rsplit("/", 1)[-1]
            for row in response_decisions.values()
            if row.parent_id == form.blind_response_id
            and row.decision_kind == unmatched_expected_group
        }
        matches = list(
            {
                (match.generated_id, match.expected_id): match
                for match in matches
            }.values()
        )
        generated_matches = [match.generated_id for match in matches]
        expected_matches = [match.expected_id for match in matches]
        if len(generated_matches) != len(set(generated_matches)) or len(expected_matches) != len(set(expected_matches)):
            raise ValueError(f"{form.blind_response_id}: approved {type_name} matches must be one-to-one")
        if set(generated_matches) & set(unmatched_generated) or set(expected_matches) & set(unmatched_expected):
            raise ValueError(f"{form.blind_response_id}: a {type_name} cannot be both matched and unmatched")
        if set(generated_matches) | set(unmatched_generated) != generated_ids:
            raise ValueError(f"{form.blind_response_id}: approved generated {type_name}s are incomplete")
        if set(expected_matches) | set(unmatched_expected) != expected_ids:
            raise ValueError(f"{form.blind_response_id}: approved expected {type_name}s are incomplete")
        values[match_group] = [match.model_dump(mode="json") for match in matches]
        values[unmatched_generated_group] = unmatched_generated
        values[unmatched_expected_group] = unmatched_expected

    generated_criterion_ids = {
        item.proposed_value.generated_id
        for item in form.item_reviews.criterion_support
    }
    criterion_support = [
        CriterionSupportDecision.model_validate(value)
        for value in values["criterion_support"]
    ]
    support_ids = [item.generated_id for item in criterion_support]
    if len(support_ids) != len(set(support_ids)) or set(support_ids) != generated_criterion_ids:
        raise ValueError(f"{form.blind_response_id}: approved criterion support is incomplete")
    values["criterion_support"] = [item.model_dump(mode="json") for item in criterion_support]

    expected_rule_ids = {
        item.proposed_value.expected_rule_id
        for item in form.item_reviews.rule_coverage
    }
    rule_coverage = [
        RuleCoverageDecision.model_validate(value) for value in values["rule_coverage"]
    ]
    covered_rule_ids = [item.expected_rule_id for item in rule_coverage]
    if len(covered_rule_ids) != len(set(covered_rule_ids)) or set(covered_rule_ids) != expected_rule_ids:
        raise ValueError(f"{form.blind_response_id}: approved rule coverage is incomplete")
    if any(
        criterion_id not in generated_criterion_ids
        for item in rule_coverage
        for criterion_id in item.covered_by_generated_criteria
    ):
        raise ValueError(f"{form.blind_response_id}: rule coverage refers to an unknown criterion")
    if any(
        len(item.covered_by_generated_criteria) != len(set(item.covered_by_generated_criteria))
        for item in rule_coverage
    ):
        raise ValueError(f"{form.blind_response_id}: rule coverage has duplicate criterion IDs")
    values["rule_coverage"] = [item.model_dump(mode="json") for item in rule_coverage]

    factual_claims = [FactualClaimProposal.model_validate(value) for value in values["factual_claims"]]
    if form.blind_response_id not in {
        match.group(1)
        for exception_ref in exception_map
        if (match := re.fullmatch(r"(B10-R\d{3})/factual_claims/inventory", exception_ref))
    }:
        values["factual_claims"] = [item.model_dump(mode="json") for item in factual_claims]
    additional_reviews = [
        AdditionalFindingReview.model_validate(value)
        for value in values["additional_finding_reviews"]
    ]
    additional_ids = [item.generated_id for item in additional_reviews]
    if len(additional_ids) != len(set(additional_ids)):
        raise ValueError(f"{form.blind_response_id}: duplicate additional finding reviews")
    values["additional_finding_reviews"] = [
        item.model_dump(mode="json") for item in additional_reviews
    ]

    return values


def convert_after_approval(
    review_dir: Path,
    mapping_path: Path,
    output_dir: Path,
    root: Path | None = None,
) -> tuple[list[AssistedEvaluationAnnotation], list[AssistedPairAssessment]]:
    root = root or Path.cwd()
    technical_set, approval, response_forms, pair_forms = validate_review_dir(review_dir, root)
    if approval.status != "approved" or approval.decision == "pending":
        raise ValueError("human approval is pending; the internal map was not opened")
    if approval.approval_source != "explicit_user_confirmation":
        raise ValueError("approval register lacks an explicit human confirmation source")
    decisions = technical_set.decisions
    exception_map = {item.item_ref: item.final_value for item in approval.exceptions}

    # The mapping is opened only after all human approval checks above pass.
    mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
    response_rows = mapping.get("responses", [])
    pair_mapping_rows = mapping.get("pairs", [])
    response_ids_in_map = [item["blind_response_id"] for item in response_rows]
    pair_ids_in_map = [item["comparison_id"] for item in pair_mapping_rows]
    expected_response_ids = {form.blind_response_id for form in response_forms}
    expected_pair_ids = {form.comparison_id for form in pair_forms}
    if (
        len(response_rows) != 11
        or len(set(response_ids_in_map)) != 11
        or set(response_ids_in_map) != expected_response_ids
        or len(pair_mapping_rows) != 5
        or len(set(pair_ids_in_map)) != 5
        or set(pair_ids_in_map) != expected_pair_ids
    ):
        raise ValueError("internal map must identify the 11 valid responses and five complete pairs")
    response_map = {item["blind_response_id"]: item for item in response_rows}
    pair_map = {item["comparison_id"]: item for item in pair_mapping_rows}
    attempt_ids = [item["attempt_id"] for item in response_rows]
    if len(set(attempt_ids)) != len(attempt_ids):
        raise ValueError("internal map contains duplicate attempt IDs")
    for form in pair_forms:
        maprow = pair_map[form.comparison_id]
        if [maprow["left_response_id"], maprow["right_response_id"]] != form.blind_response_ids:
            raise ValueError(f"internal map pair order differs for {form.comparison_id}")
        left = response_map[maprow["left_response_id"]]
        right = response_map[maprow["right_response_id"]]
        if maprow["left_strategy"] != left["strategy"] or maprow["right_strategy"] != right["strategy"]:
            raise ValueError(f"internal map pair strategies disagree for {form.comparison_id}")
        if {left["strategy"], right["strategy"]} != {"ZERO_SHOT", "FEW_SHOT"}:
            raise ValueError(f"internal map pair is not cross-strategy for {form.comparison_id}")
        if left["sample_id"] != right["sample_id"]:
            raise ValueError(f"internal map pair does not refer to one story for {form.comparison_id}")

    annotations: list[AssistedEvaluationAnnotation] = []
    response_decisions = {
        item.item_ref: item for item in decisions if item.scope == "response"
    }
    for form in response_forms:
        mapping_row = response_map.get(form.blind_response_id)
        if mapping_row is None:
            raise ValueError(f"internal map misses {form.blind_response_id}")
        approved_values = _approved_response_values(form, response_decisions, exception_map)

        def values(
            group: str,
            resolved_values: dict[str, list[Any]] = approved_values,
        ) -> list[Any]:
            return resolved_values[group]

        def typed(kind: str, cls: Any) -> list[Any]:
            output = []
            for value in values(kind):
                output.append(cls.model_validate(value))
            return output

        inventory_ref = f"{form.blind_response_id}/factual_claims/inventory"
        inventory_override = exception_map.get(inventory_ref)
        claims = (
            [claim.model_dump(mode="json") for claim in map(FactualClaimProposal.model_validate, inventory_override)]
            if inventory_override is not None
            else values("factual_claims")
        )
        supported_count = sum(bool(claim["supported"]) for claim in claims)
        supplementary = [
            AdditionalFindingReview.model_validate(value)
            for value in values("additional_finding_reviews")
        ]
        annotation = AssistedEvaluationAnnotation(
            experiment_id=EXPERIMENT_ID,
            attempt_id=mapping_row["attempt_id"],
            sample_id=mapping_row["sample_id"],
            strategy=mapping_row["strategy"],
            review_status="single_human_ai_assisted_approved",
            review_mode="single_human_ai_assisted_post_collection",
            provenance="ai_assisted_proposal",
            approval_set_sha256=approval.review_set_sha256,
            reviewer_ref=approval.approved_by_ref,
            reviewed_on=approval.approved_on,
            issue_matches=typed("issue_matches", SemanticMatch),
            unmatched_generated_issue_ids=values("unmatched_generated_issue_ids"),
            unmatched_expected_issue_ids=values("unmatched_expected_issue_ids"),
            criterion_matches=typed("criterion_matches", SemanticMatch),
            unmatched_generated_criterion_ids=values("unmatched_generated_criterion_ids"),
            unmatched_expected_criterion_ids=values("unmatched_expected_criterion_ids"),
            rule_coverage=typed("rule_coverage", RuleCoverageDecision),
            criterion_support=typed("criterion_support", CriterionSupportDecision),
            factual_claims_reviewed=len(claims),
            unsupported_factual_claims=len(claims) - supported_count,
            supplementary_review_status="single_human_ai_assisted_approved",
            additional_finding_reviews=supplementary,
        )
        annotations.append(annotation)

    pair_assessments: list[AssistedPairAssessment] = []
    for form in pair_forms:
        maprow = pair_map.get(form.comparison_id)
        if maprow is None:
            raise ValueError(f"internal map misses {form.comparison_id}")
        rows = _map_by_parent(decisions, form.comparison_id)
        data = {
            item.decision_kind: _effective_value(item, exception_map)
            for item in rows.values()
        }
        rationale_parts = [
            f"{item.decision_kind}: {item.rationale}"
            for item in rows.values()
        ]
        rationale_parts.extend(
            f"Exceção humana `{exception.item_ref}`: {exception.rationale}"
            for exception in approval.exceptions
            if exception.item_ref in rows
        )
        pair_assessments.append(
            AssistedPairAssessment(
                schema_version="b12-assisted-pair-assessment-v1.0",
                experiment_id=EXPERIMENT_ID,
                comparison_id=form.comparison_id,
                blind_response_ids=form.blind_response_ids,
                left_attempt_id=response_map[maprow["left_response_id"]]["attempt_id"],
                right_attempt_id=response_map[maprow["right_response_id"]]["attempt_id"],
                left_strategy=maprow["left_strategy"],
                right_strategy=maprow["right_strategy"],
                review_status="single_human_ai_assisted_approved",
                review_mode="single_human_ai_assisted_post_collection",
                provenance="ai_assisted_proposal",
                approval_set_sha256=approval.review_set_sha256,
                reviewer_ref=approval.approved_by_ref,
                reviewed_on=approval.approved_on,
                issue_equivalence=data["issue_equivalence"],
                criterion_equivalence=data["criterion_equivalence"],
                question_equivalence=data["question_equivalence"],
                risk_equivalence=data["risk_equivalence"],
                overall_semantic_equivalence=data["overall_semantic_equivalence"],
                observed_differences=data["observed_differences"],
                rationale=(
                    "Aprovado no conjunto cego vinculado ao hash, com proveniência assistida. "
                    + " ".join(rationale_parts)
                ),
            )
        )

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "assisted-annotations.jsonl").write_text(
        "".join(
            json.dumps(item.model_dump(mode="json"), ensure_ascii=False, sort_keys=True) + "\n"
            for item in annotations
        ),
        encoding="utf-8",
    )
    (output_dir / "assisted-pair-assessments.jsonl").write_text(
        "".join(
            json.dumps(item.model_dump(mode="json"), ensure_ascii=False, sort_keys=True) + "\n"
            for item in pair_assessments
        ),
        encoding="utf-8",
    )
    return annotations, pair_assessments


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    schema_parser = subparsers.add_parser("write-schemas")
    schema_parser.add_argument("--schema-dir", type=Path, default=Path("research/evaluation/schemas"))
    prepare_parser = subparsers.add_parser("prepare")
    prepare_parser.add_argument("--root", type=Path, default=Path.cwd())
    prepare_parser.add_argument("--review-dir", type=Path, default=REVIEW_DIR)
    revise_parser = subparsers.add_parser("revise-v2")
    revise_parser.add_argument("--root", type=Path, default=Path.cwd())
    revise_parser.add_argument("--review-dir", type=Path, default=REVIEW_DIR)
    refresh_parser = subparsers.add_parser("refresh")
    refresh_parser.add_argument("--root", type=Path, default=Path.cwd())
    refresh_parser.add_argument("--review-dir", type=Path, default=REVIEW_DIR)
    validate_parser = subparsers.add_parser("validate")
    validate_parser.add_argument("--review-dir", type=Path, default=REVIEW_DIR)
    convert_parser = subparsers.add_parser("convert")
    convert_parser.add_argument("--review-dir", type=Path, default=REVIEW_DIR)
    convert_parser.add_argument(
        "--blind-map", type=Path, default=Path("research/evaluation/internal") / f"{EXPERIMENT_ID}.blind-map.json"
    )
    convert_parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "write-schemas":
            paths = write_schemas(args.schema_dir)
            print(json.dumps({"schemas": [str(path) for path in paths]}))
            return 0
        if args.command == "prepare":
            paths = prepare_review_set(args.root, args.root / args.review_dir)
            print(json.dumps({"prepared": [str(path) for path in paths]}, ensure_ascii=False))
            return 0
        if args.command == "revise-v2":
            paths = prepare_revision_v2(args.root, args.root / args.review_dir)
            print(json.dumps({"prepared": [str(path) for path in paths]}, ensure_ascii=False))
            return 0
        if args.command == "refresh":
            paths = refresh_pending_review_set(args.root, args.root / args.review_dir)
            print(json.dumps({"refreshed": [str(path) for path in paths]}, ensure_ascii=False))
            return 0
        if args.command == "validate":
            technical_set, approval, response_forms, pair_forms = validate_review_dir(args.review_dir)
            print(
                json.dumps(
                    {
                        "status": "pending_human_approval" if approval.status != "approved" else "approved",
                        "responses": len(response_forms),
                        "pairs": len(pair_forms),
                        "decisions": len(technical_set.decisions),
                        "review_set_sha256": approval.review_set_sha256,
                        "map_opened": False,
                    },
                    ensure_ascii=False,
                )
            )
            return 0
        annotations, pairs = convert_after_approval(
            args.review_dir, args.blind_map, args.output_dir
        )
        print(json.dumps({"converted_annotations": len(annotations), "converted_pairs": len(pairs)}))
        return 0
    except (OSError, ValueError, ValidationError, json.JSONDecodeError) as error:
        print(f"assisted review error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
