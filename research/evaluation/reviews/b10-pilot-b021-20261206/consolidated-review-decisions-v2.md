# Revisão consolidada das decisões B10 — v2

Conjunto: `technical-review-set-v2.json`; SHA-256 `2dc50b94f66ed1be0ea14b3e2719f1f1d66b0fdbb1a5f46b2177806a282c35a8`. Base v1: `eeceeb84bdc50e39f2f3bd841d9907bcfde9efa326df10f2b9a46bdde4fa0979`.

Este adendo mantém os formulários e propostas originais. A revisão v2 aplica as seis exceções solicitadas e a atualização dependente da cobertura R007-R04. Todas as recomendações permanecem `ai_assisted_proposal` e aguardam aprovação humana consolidada.

| Decisão | Alteração v1 → v2 | Valor recomendado na v2 | Justificativa resumida |
|---|---|---|---|
| `B10-R001/criterion_support/C2` | revise → retain; classifica C2 como sustentado. | `{"generated_id": "C2", "supported_or_labeled_as_hypothesis": true}` | A regra permite envio até 30 dias; após essa janela, o pedido está fora do prazo de negócio. A rejeição genérica no Then é a aplicação direta desse limite e não afirma uma transição formal de status distinta. Classificação proposta: sustentado. |
| `B10-R001/factual_claims/003` | revise → retain; classifica a afirmação como sustentada. | `{"claim": "Envio após 30 dias é rejeitado", "rationale": "Sustentada pela entrada ou inferência direta.", "supported": true}` | A frase sobre rejeição é sustentada como aplicação do limite de envio de até 30 dias: depois da janela a solicitação está fora da regra. Não se infere estado interno, código de falha ou fluxo formal adicional. |
| `B10-R007/rule_coverage/B02-EVAL-003-R04` | retain → revise; inclui C1/C2 como representação parcial de R04. | `{"covered_by_generated_criteria": ["C1", "C2"], "expected_rule_id": "B02-EVAL-003-R04"}` | Atualização dependente do match C2 ↔ B02-EVAL-003-C02. C1 representa confirmação com vaga e C2 a entrada na lista quando há posições; a recusa quando a lista já está cheia não é representada. A cobertura é parcial e sua marcação binária significa presença de representação. |
| `B10-R007/unmatched_generated_criterion_ids/C2` | human_attention → revise; pareia C2 com B02-EVAL-003-C02. | `{"matched_expected_id": "B02-EVAL-003-C02"}` | Recomenda-se o match com B02-EVAL-003-C02 pelo núcleo semântico de entrada na lista de espera, de modo consistente com o match por núcleo de R003-C1. A correspondência não apaga as ressalvas: C2 não explicita a posição final e formula a inserção como automática; a sustentação permanece uma decisão separada. |
| `B10-R007/unmatched_expected_criterion_ids/B02-EVAL-003-C02` | human_attention → revise; registro simétrico do pareamento com C2. | `{"matched_generated_id": "C2"}` | Registro simétrico de C2 ↔ B02-EVAL-003-C02 pelo núcleo de entrada na lista de espera. A regra ordena a lista pelo instante de entrada, mas a ressalva sobre posição/entrada automática fica preservada; o match de núcleo não declara equivalência integral de cada cláusula. |
| `B10-R009/criterion_support/C3` | revise → retain; classifica C3 como sustentado. | `{"generated_id": "C3", "supported_or_labeled_as_hypothesis": true}` | Consistente com R001-C2: enviar após 30 dias está fora da janela permitida, e a rejeição genérica é a consequência de negócio da tentativa inválida. O critério não afirma uma transição formal de status separada. Classificação proposta: sustentado. |
| `B10-R009/factual_claims/006` | revise → retain; classifica a afirmação como sustentada. | `{"claim": "Envio após 30 dias é recusado", "rationale": "Sustentada pela entrada ou inferência direta.", "supported": true}` | Consistente com R001/factual_claims/003: a rejeição genérica de uma solicitação fora da janela aplica o limite temporal de negócio; não implica um status interno não descrito. |

## Convenção de cobertura preservada

A rubrica e a implementação existentes definem cobertura binária pela presença de ao menos um critério associado à regra. A v2 não muda essa métrica. O conjunto registra qualificações parciais em campo separado; elas identificam limites/ramos ainda não exercitados e não alteram numeradores nem denominadores.

| Referência de cobertura | Qualificação parcial |
|---|---|
| `B10-R001/rule_coverage/B02-EVAL-004-R01` | C1 inclui valor, data, categoria e nota detalhada, mas não explicita que a nota foi emitida para a empresa. A regra está representada, com esse requisito documental parcial. |
| `B10-R001/rule_coverage/B02-EVAL-004-R02` | C1 exercita a rota dentro do prazo (<30 dias), mas não testa o limite inclusivo exato de 30 dias. |
| `B10-R001/rule_coverage/B02-EVAL-004-R04` | C1 representa a faixa abaixo de R$ 500, mas não a sequência de aprovações para R$ 500 ou mais. |
| `B10-R003/rule_coverage/B02-EVAL-002-R04` | C1 representa a faixa permitida, mas não testa separadamente a inclusão exata de R$ 10 e R$ 200. |
| `B10-R004/rule_coverage/B02-EVAL-002-R04` | C1 representa a faixa permitida, mas não testa separadamente a inclusão exata de R$ 10 e R$ 200. |
| `B10-R006/rule_coverage/B02-EVAL-005-R01` | C1 encaminha o pedido para aprovação do gestor; não especifica o resultado da decisão de aprovação. |
| `B10-R007/rule_coverage/B02-EVAL-003-R01` | C1 representa o intervalo de datas, mas omite inclusividade explícita e o fuso de Brasília. |
| `B10-R007/rule_coverage/B02-EVAL-003-R04` | C1 e C2 representam matrícula com vaga e entrada em lista de espera disponível. Não representam a recusa quando a lista já tem dez posições; o automatismo da entrada em C2 também permanece uma ressalva de sustentação separada. |
| `B10-R009/rule_coverage/B02-EVAL-004-R01` | C1/C2 incluem os dados e nota detalhada, mas não explicitam que a nota foi emitida para a empresa. |
| `B10-R009/rule_coverage/B02-EVAL-004-R02` | C1/C2 exercitam despesas com menos de 30 dias e C3 a regra de prazo excedido; não há critério específico para testar o limite inclusivo exato de 30 dias. |
| `B10-R010/rule_coverage/B02-EVAL-005-R01` | C1 encaminha o pedido para aprovação do gestor, mas não cobre uma decisão final de aprovação. A regra está representada, não exaurida. |

## Consistência técnica

- R001-C2 e R009-C3 aplicam a mesma leitura do limite de 30 dias: envio fora da janela não é elegível; a rejeição genérica não afirma um estado formal adicional.
- R002-C3 e R008-C1 permanecem não sustentados: instalação concluída é condição necessária, não gatilho suficiente de ativação automática.
- R007-C2/C02 é pareado pelo núcleo de entrada na lista; a ressalva sobre automatismo e posição final permanece fora da equivalência integral e sustentação continua separada.
- R003-C1 mantém o match pelo núcleo de crédito do saldo; a cláusula de exibição pós-pagamento continua ressalvada em sustentação.
- Nenhuma alteração em `metrics.py`, nos gabaritos congelados, nos registros experimentais ou no status de aprovação.

Para contexto integral das histórias, gabaritos e respostas Gemini das 18 controvérsias, consulte `consolidated-review-decisions-v1.md`; esse arquivo registra o estado anterior e não substitui os valores v2 hasheados.
