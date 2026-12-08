# Tabela e figuras reproduzíveis — b10-pilot-b021-20261206

Dados calculados a partir do export JSON oficial do experimento; cada tentativa é conferida com o log JSONL append-only e o CSV existente. A execução não faz chamadas de rede nem altera os artefatos-fonte.

## Resumo operacional

| Estratégia | Tentativas | Concluídas | Falhas | Conclusão | Latência média (ms) | Mediana (ms) | Tokens totais conhecidos | Tentativas sem tokens | BDD estrutural válido |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ZERO_SHOT | 6 | 5 | 1 | 83.333% | 9665.833 | 4992.000 | 12611 | 1 | 11/11 |
| FEW_SHOT | 6 | 6 | 0 | 100.000% | 4383.833 | 4319.500 | 29479 | 0 | 13/13 |

Total: **11/12 concluídas**; 1 falha(s); latência média 7024.833 ms, mediana 4662.000 ms, mínimo 3403 ms, máximo 35010 ms. Tokens conhecidos: 42090; tentativas com tokens desconhecidos: 1.

BDD é somente estrutural (campos Given/When/Then não vazios): 24/24. Não houve parsing Gherkin nem avaliação de qualidade semântica.

A revisão consolidada foi aprovada em 2026-12-07 para o conjunto v2 vinculado ao hash registrado no relatório de pesquisa. O mapa foi revelado somente após essa aprovação. As classificações continuam com proveniência `ai_assisted_proposal` e representam uma revisão humana individual assistida por IA, sem avaliação independente ou adjudicação.

Intervalo mínimo observado entre timestamps UTC persistidos: 59.740924 s; intervalo declarado: 60.000000 s; intervalos menores: 1. O instante monotônico da invocação ao provider não foi persistido, portanto o intervalo de parede não comprova o espaçamento exato das chamadas.

## Métricas semânticas

As 11 respostas válidas foram aprovadas no conjunto de revisão individual assistida por IA, com proveniência `ai_assisted_proposal`. A consolidação abaixo usa numeradores e denominadores do avaliador versionado; isso não corresponde a avaliações independentes ou adjudicação.

### Métricas por estratégia

| Estratégia | P | R | F1 | Critérios | Regras | Sustentação | BDD | Sem suporte |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| FEW_SHOT | 0.800 (4/5) | 0.250 (4/16) | 0.381 (8/21) | 0.324 (11/34) | 0.576 (19/33) | 0.846 (11/13) | 1.000 (13/13) | 0.058 (3/52) |
| ZERO_SHOT | 0.833 (5/6) | 0.385 (5/13) | 0.526 (10/19) | 0.269 (7/26) | 0.481 (13/27) | 0.455 (5/11) | 1.000 (11/11) | 0.146 (6/41) |

### Métricas por categoria

| Categoria | P | R | F1 | Critérios | Regras | Sustentação | BDD | Sem suporte |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| complex | 0.000 (0/2) | 0.000 (0/7) | 0.000 (0/9) | 0.250 (6/24) | 0.500 (11/22) | 0.875 (7/8) | 1.000 (8/8) | 0.033 (1/30) |
| problematic | 1.000 (6/6) | 0.333 (6/18) | 0.500 (12/24) | 0.214 (3/14) | 0.389 (7/18) | 0.429 (3/7) | 1.000 (7/7) | 0.167 (5/30) |
| simple | 1.000 (3/3) | 0.750 (3/4) | 0.857 (6/7) | 0.409 (9/22) | 0.700 (14/20) | 0.667 (6/9) | 1.000 (9/9) | 0.091 (3/33) |

### Estratégia por categoria

| Categoria / estratégia | P | R | F1 | Critérios | Regras | Sustentação | BDD | Sem suporte |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| complex / FEW_SHOT | 0.000 (0/1) | 0.000 (0/5) | 0.000 (0/6) | 0.312 (5/16) | 0.571 (8/14) | 0.833 (5/6) | 1.000 (6/6) | 0.048 (1/21) |
| complex / ZERO_SHOT | 0.000 (0/1) | 0.000 (0/2) | 0.000 (0/3) | 0.125 (1/8) | 0.375 (3/8) | 1.000 (2/2) | 1.000 (2/2) | 0.000 (0/9) |
| problematic / FEW_SHOT | 1.000 (3/3) | 0.333 (3/9) | 0.500 (6/12) | 0.286 (2/7) | 0.444 (4/9) | 0.667 (2/3) | 1.000 (3/3) | 0.133 (2/15) |
| problematic / ZERO_SHOT | 1.000 (3/3) | 0.333 (3/9) | 0.500 (6/12) | 0.143 (1/7) | 0.333 (3/9) | 0.250 (1/4) | 1.000 (4/4) | 0.200 (3/15) |
| simple / FEW_SHOT | 1.000 (1/1) | 0.500 (1/2) | 0.667 (2/3) | 0.364 (4/11) | 0.700 (7/10) | 1.000 (4/4) | 1.000 (4/4) | 0.000 (0/16) |
| simple / ZERO_SHOT | 1.000 (2/2) | 1.000 (2/2) | 1.000 (4/4) | 0.455 (5/11) | 0.700 (7/10) | 0.400 (2/5) | 1.000 (5/5) | 0.176 (3/17) |

### Resultados por história e estratégia

| História | Categoria | Estratégia | Estado de revisão | P | R | F1 | Critérios | Regras | Sustentação | BDD | Sem suporte |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B02-EVAL-001 | simple | ZERO_SHOT | single_human_ai_assisted_approved | 1.000 (1/1) | 1.000 (1/1) | 1.000 (2/2) | 0.750 (3/4) | 1.000 (4/4) | 0.333 (1/3) | 1.000 (3/3) | 0.200 (2/10) |
| B02-EVAL-001 | simple | FEW_SHOT | single_human_ai_assisted_approved | N/A (0/0) | 0.000 (0/1) | 0.000 (0/1) | 0.500 (2/4) | 0.750 (3/4) | 1.000 (2/2) | 1.000 (2/2) | 0.000 (0/8) |
| B02-EVAL-002 | simple | ZERO_SHOT | single_human_ai_assisted_approved | 1.000 (1/1) | 1.000 (1/1) | 1.000 (2/2) | 0.286 (2/7) | 0.500 (3/6) | 0.500 (1/2) | 1.000 (2/2) | 0.143 (1/7) |
| B02-EVAL-002 | simple | FEW_SHOT | single_human_ai_assisted_approved | 1.000 (1/1) | 1.000 (1/1) | 1.000 (2/2) | 0.286 (2/7) | 0.667 (4/6) | 1.000 (2/2) | 1.000 (2/2) | 0.000 (0/8) |
| B02-EVAL-003 | complex | ZERO_SHOT | missing | N/A (0/0) | N/A (0/0) | N/A (0/0) | N/A (0/0) | N/A (0/0) | N/A (0/0) | N/A (0/0) | N/A (0/0) |
| B02-EVAL-003 | complex | FEW_SHOT | single_human_ai_assisted_approved | 0.000 (0/1) | 0.000 (0/3) | 0.000 (0/4) | 0.250 (2/8) | 0.667 (4/6) | 0.500 (1/2) | 1.000 (2/2) | 0.091 (1/11) |
| B02-EVAL-004 | complex | ZERO_SHOT | single_human_ai_assisted_approved | 0.000 (0/1) | 0.000 (0/2) | 0.000 (0/3) | 0.125 (1/8) | 0.375 (3/8) | 1.000 (2/2) | 1.000 (2/2) | 0.000 (0/9) |
| B02-EVAL-004 | complex | FEW_SHOT | single_human_ai_assisted_approved | N/A (0/0) | 0.000 (0/2) | 0.000 (0/2) | 0.375 (3/8) | 0.500 (4/8) | 1.000 (4/4) | 1.000 (4/4) | 0.000 (0/10) |
| B02-EVAL-005 | problematic | ZERO_SHOT | single_human_ai_assisted_approved | 1.000 (1/1) | 0.250 (1/4) | 0.400 (2/5) | 0.333 (1/3) | 0.667 (2/3) | 1.000 (1/1) | 1.000 (1/1) | 0.000 (0/5) |
| B02-EVAL-005 | problematic | FEW_SHOT | single_human_ai_assisted_approved | 1.000 (1/1) | 0.250 (1/4) | 0.400 (2/5) | 0.333 (1/3) | 0.667 (2/3) | 1.000 (1/1) | 1.000 (1/1) | 0.000 (0/6) |
| B02-EVAL-006 | problematic | ZERO_SHOT | single_human_ai_assisted_approved | 1.000 (2/2) | 0.400 (2/5) | 0.571 (4/7) | 0.000 (0/4) | 0.167 (1/6) | 0.000 (0/3) | 1.000 (3/3) | 0.300 (3/10) |
| B02-EVAL-006 | problematic | FEW_SHOT | single_human_ai_assisted_approved | 1.000 (2/2) | 0.400 (2/5) | 0.571 (4/7) | 0.250 (1/4) | 0.333 (2/6) | 0.500 (1/2) | 1.000 (2/2) | 0.222 (2/9) |

Cobertura de regras permanece binária por presença de representação: ao menos um critério associado. Anotações de cobertura parcial não mudam numeradores nem denominadores.

### Comparação semântica dos cinco pares

Equivalência é uma comparação de semelhança, não uma métrica direcional de superioridade.

| Par | História | Issues | Critérios | Perguntas | Riscos | Equivalência geral |
|---|---|---:|---:|---:|---:|---:|
| B10-P001 | B02-EVAL-001 | Não | Não | Não | Sim | Não |
| B10-P002 | B02-EVAL-002 | Sim | Não | Sim | Sim | Não |
| B10-P003 | B02-EVAL-004 | Não | Não | Não | Sim | Não |
| B10-P004 | B02-EVAL-005 | Sim | Sim | Sim | Sim | Sim |
| B10-P005 | B02-EVAL-006 | Sim | Não | Sim | Sim | Não |

| Dimensão | Equivalentes / pares | Taxa |
|---|---:|---:|
| issue_equivalence | 3/5 | 0.600 |
| criterion_equivalence | 1/5 | 0.200 |
| question_equivalence | 3/5 | 0.600 |
| risk_equivalence | 5/5 | 1.000 |
| overall_semantic_equivalence | 1/5 | 0.200 |

### Líder observado por dimensão

| Escopo | Dimensão | Zero-shot | Few-shot | Líder observado |
|---|---|---:|---:|---|
| semantic | precision | 0.833 | 0.800 | ZERO_SHOT |
| semantic | recall | 0.385 | 0.250 | ZERO_SHOT |
| semantic | f1 | 0.526 | 0.381 | ZERO_SHOT |
| semantic | acceptance_criteria_coverage | 0.269 | 0.324 | FEW_SHOT |
| semantic | reference_rule_coverage | 0.481 | 0.576 | FEW_SHOT |
| semantic | criterion_support_rate | 0.455 | 0.846 | FEW_SHOT |
| semantic | hallucination_rate | 0.146 | 0.058 | FEW_SHOT |
| semantic | bdd_validity | 1.000 | 1.000 | tie |
| operational | completion_rate | 0.833 | 1.000 | FEW_SHOT |
| operational | mean_latency_ms | 9665.833 | 4383.833 | FEW_SHOT |
| operational | mean_known_total_tokens | 2522.200 | 4913.167 | ZERO_SHOT |

### Interpretação e limitações semânticas

- A avaliação foi individual, assistida por IA e aprovada após a coleta; não houve duas avaliações independentes, concordância entre avaliadores ou adjudicação.
- A amostra tem seis histórias sintéticas e uma observação por estratégia; uma tentativa zero-shot falhou. Não há teste de significância nem base para causalidade ou generalização.
- A taxa factual usa o inventário proposto aprovado (93 afirmações); atomicidade e exaustividade da segmentação limitam sua interpretação.
- BDD é estrutural; cobertura de regras indica presença de representação e não cobertura completa de cenários.
- [Relatório final JSON/CSV/Markdown e gráficos](../../../research/results/b10-pilot-b021-20261206.md).

## Figuras

- [Estado das tentativas por estratégia](../figures/b10-status-by-strategy.svg)
- [Latência agregada por estratégia](../figures/b10-latency-by-strategy.svg)
- [Métricas semânticas por estratégia](../../../research/results/b10-pilot-b021-20261206-semantic-metrics.svg)
- [Comparação operacional por estratégia](../../../research/results/b10-pilot-b021-20261206-operational-comparison.svg)
- [Equivalência nos pares](../../../research/results/b10-pilot-b021-20261206-pair-equivalence.svg)

## Proveniência reproduzível

- Experimento: `b10-pilot-b021-20261206`; provedor `gemini`; modelo solicitado `gemini-3.5-flash-lite`; `is_fake=false`.
- Chamadas planejadas: 12; chamadas observadas: 12.
- Manifesto SHA-256: `29124457202aee8fcd6d968058c61cc8ac69fcf86b025e5af549e420cc6d0adb`.
- Log JSONL SHA-256: `151a9430b2b54350334272c7be2cd7cd2124ce04964d0318dc36251158f31ea4`.
- Export JSON SHA-256: `e8518d8ded32be4c00865ae2263ac7f59e8be2103f473b7a1106019b722910de`.
- Export CSV SHA-256: `a0925e88d8c1c01031f118027ab72e5cd56fd0be4375ef89e6bfa191f9875265`.
- Export Markdown SHA-256: `891003497d56c9d9fb0e56dcc9422580d36e3032f0b71f998282cbef59483586`.
- Os hashes B02/protocolo registrados no manifesto são conferidos pelo gerador antes de produzir saídas.
- Regenerar a partir da raiz: `python3 docs/academic/scripts/build_b10_artifacts.py`; conferir reprodutibilidade: `python3 docs/academic/scripts/build_b10_artifacts.py --check`.
