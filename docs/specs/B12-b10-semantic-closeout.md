# B12 — Fechamento semântico B10

- **Estado:** concluído em 2026-12-07, após aprovação humana consolidada.
- **Experimento:** `b10-pilot-b021-20261206`.
- **Rastreabilidade:** RF-19/RF-20, T19/T20, backlog B10/B12.
- **Método:** `b12-assisted-semantic-review-v0.1`, adotado após a coleta.
- **Conjunto aprovado:** v2, SHA-256 `2dc50b94f66ed1be0ea14b3e2719f1f1d66b0fdbb1a5f46b2177806a282c35a8`.

## Decisão e proveniência

Em 2026-12-07, Lidia Galdino confirmou explicitamente a aprovação consolidada das 307 decisões do conjunto v2 pelo hash acima, sem exceções. O registro está em `research/evaluation/reviews/b10-pilot-b021-20261206/consolidated-approval-v2.json`, com `approval_source: explicit_user_confirmation`, `decision: approve_all` e `status: approved`.

A conversão produziu 11 anotações e cinco avaliações pareadas com `review_mode: single_human_ai_assisted_post_collection` e `provenance: ai_assisted_proposal`. Não foram criadas avaliações independentes, medidas de concordância interavaliadoras ou adjudicações. A aprovação metodológica e a aprovação do conjunto ocorreram após a coleta de 06/12/2026.

## Resultados semânticos por estratégia

Valores microagregados com numerador/denominador. F1 usa `2TP/(2TP+FP+FN)`. N/A não é substituído por zero.

| Estratégia | Precisão | Recall | F1 | Cobertura de critérios | Cobertura de regras | Sustentação | BDD estrutural | Afirmações sem suporte |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ZERO_SHOT (5 respostas avaliadas) | 0,833 (5/6) | 0,385 (5/13) | 0,526 (10/19) | 0,269 (7/26) | 0,481 (13/27) | 0,455 (5/11) | 1,000 (11/11) | 0,146 (6/41) |
| FEW_SHOT (6 respostas avaliadas) | 0,800 (4/5) | 0,250 (4/16) | 0,381 (8/21) | 0,324 (11/34) | 0,576 (19/33) | 0,846 (11/13) | 1,000 (13/13) | 0,058 (3/52) |

**Líderes observados:** ZERO_SHOT em precisão, recall e F1; FEW_SHOT em cobertura de critérios, cobertura de regras, sustentação e menor taxa de afirmações sem suporte; empate em validade BDD estrutural. São diferenças descritivas da amostra, sem teste de significância. A quantidade de respostas válidas difere por estratégia porque uma tentativa ZERO_SHOT falhou.

## Comparação dos cinco pares completos

| Dimensão | Equivalentes / pares | Taxa |
|---|---:|---:|
| Issues | 3/5 | 0,600 |
| Critérios | 1/5 | 0,200 |
| Perguntas | 3/5 | 0,600 |
| Riscos | 5/5 | 1,000 |
| Equivalência semântica geral | 1/5 | 0,200 |

Equivalência é uma medida de semelhança pareada, não de superioridade. Detalhes por par, história e categoria estão no [relatório final B10](../../research/results/b10-pilot-b021-20261206.md) e em `research/results/b10-pilot-b021-20261206-semantic-pairs.csv`.

## Resultados operacionais preservados

As 12 tentativas originais permanecem inalteradas: 11 concluídas e uma falha `LLM_OUTPUT_INCOMPLETE` (5.241 ms), conclusão total de 11/12 (91,7%). A latência média foi 7.024,833 ms, mediana 4.662 ms, mínimo 3.403 ms e máximo 35.010 ms. Foram conhecidos 42.090 tokens em 11 tentativas; o uso da falha é desconhecido.

Por estratégia, ZERO_SHOT teve conclusão 5/6, média de latência 9.665,833 ms e 12.611 tokens conhecidos em cinco tentativas. FEW_SHOT teve conclusão 6/6, média 4.383,833 ms e 29.479 tokens conhecidos em seis tentativas. A média de tokens conhecidos por tentativa foi 2.522,2 para ZERO_SHOT (n=5 conhecidos) e 4.913,167 para FEW_SHOT (n=6). Assim, FEW_SHOT apresentou maior conclusão e menor latência observada; ZERO_SHOT teve menor consumo médio conhecido, com denominador e falha distintos.

O menor intervalo entre timestamps UTC persistidos foi 59,740924 s, 0,259076 s abaixo do mínimo configurado de 60 s. O registro não contém o instante monotônico de invocação; não é possível concluir que a requisição efetiva violou o espaçamento. O schema B10 não persiste status HTTP: HTTP 503 não pode ser confirmado. A falha incompleta não guarda `finish_reason` nem tokens para determinar sua causa.

## Interpretação e ameaças à validade

- O corpus é sintético, pequeno (seis histórias), em português e cobre três categorias; cada combinação tinha apenas uma execução planejada.
- Uma tentativa ZERO_SHOT falhou, reduzindo a comparação semântica para 5 respostas ZERO_SHOT contra 6 FEW_SHOT; só cinco histórias têm pares completos.
- A ordem foi fixa, sem aleatorização ou contrabalançamento. Não há repetições nem teste de significância; não atribuir causalidade ou superioridade geral à estratégia.
- A revisão humana individual assistida por IA foi aprovada após a coleta. O aceite do conjunto em bloco não cria registros de 307 deliberações individuais, avaliações independentes ou adjudicação; risco de ancoragem permanece.
- A rubrica B02 também tem proveniência assistida e revisão humana única, não um padrão-ouro independente.
- O inventário factual aprovado contém 93 proposições, das quais 9 foram classificadas sem suporte. Atomicidade e exaustividade do inventário limitam a taxa factual.
- BDD mede presença estrutural de campos, não parsing Gherkin, testabilidade semântica ou execução.
- Cobertura de regra significa representação por pelo menos um critério associado; qualificações de cobertura parcial são metadados e não alteram a definição binária nem seus denominadores.
- Tokens ausentes na tentativa incompleta e sinais de provider não persistidos limitam custo e diagnóstico. Não alterar retrospectivamente os registros originais.

## Artefatos finais

- Aprovação: `research/evaluation/reviews/b10-pilot-b021-20261206/consolidated-approval-v2.json` e `.md`.
- Anotações convertidas: `research/evaluation/annotations/approved/b10-pilot-b021-20261206/assisted-annotations.jsonl`.
- Comparações pareadas: `research/evaluation/annotations/approved/b10-pilot-b021-20261206/assisted-pair-assessments.jsonl`.
- Mapeamento revelado após aprovação: `research/results/b10-pilot-b021-20261206-revealed-blind-map.json`.
- Exports: `research/results/b10-pilot-b021-20261206.{json,csv,md}`.
- Tabela de pares: `research/results/b10-pilot-b021-20261206-semantic-pairs.csv`.
- Linhagem dos exports anteriores e finais: `research/results/b10-pilot-b021-20261206-export-lineage.json`.
- Gráficos SVG: `research/results/b10-pilot-b021-20261206-semantic-metrics.svg`, `b10-pilot-b021-20261206-operational-comparison.svg` e `b10-pilot-b021-20261206-pair-equivalence.svg`.
- Tabela e dados acadêmicos: `docs/academic/tables/b10-operational-summary.md`, `docs/academic/data/b10-operational-summary.json`, `b10-operational-summary.csv` e `b10-semantic-summary.csv`.

Nenhuma chamada Gemini ou repetição experimental ocorreu. O corpus congelado B02 e os registros JSONL originais não foram modificados.

Os exports derivados JSON/CSV/Markdown no caminho canônico foram regenerados após a aprovação para incluir métricas semânticas; os hashes anteriores e finais estão registrados no arquivo de linhagem. O manifesto e o log append-only mantêm os hashes originais.

## Validação offline

- `research.evaluation.assisted_review validate`: aprovação, hash v2, 11 respostas, cinco pares e 307 decisões válidos antes de abrir o mapa.
- `research.tests`: 56 testes passaram.
- Ruff em `research/evaluation` e `research/tests`: passou.
- Validador B02 e schemas Pydantic/JSON Schema: aprovados; exports e pares reconciliados com as 12 tentativas locais.
- Gerador acadêmico `build_b10_artifacts.py --check`: saídas correspondem aos exports finais.
