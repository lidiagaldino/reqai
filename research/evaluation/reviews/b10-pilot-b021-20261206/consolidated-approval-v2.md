# Aprovação humana consolidada — B10/B12, conjunto v2

Experimento: `b10-pilot-b021-20261206`  
Método: `b12-assisted-semantic-review-v0.1` (aprovado após a coleta)  
Conjunto técnico cego: `technical-review-set-v2.json`  
Substitui SHA-256 v1: `eeceeb84bdc50e39f2f3bd841d9907bcfde9efa326df10f2b9a46bdde4fa0979`  
SHA-256 para aprovação: `2dc50b94f66ed1be0ea14b3e2719f1f1d66b0fdbb1a5f46b2177806a282c35a8`

## Estado

**APROVADO — aprovação humana consolidada registrada em 2026-12-07.** Lidia Galdino aprovou todas as 307 decisões deste conjunto pelo SHA-256 indicado, sem exceções. O registro está em `consolidated-approval-v2.json`, com origem `explicit_user_confirmation`.

## Escopo

A aprovação única abrange os 307 itens do conjunto cego por este SHA-256. A v2 preserva os 307 `item_ref` e a proveniência `ai_assisted_proposal`; altera quatro valores de apoio factual, cria um match simétrico R007-C2/C02 em duas decisões e atualiza a cobertura dependente R007-R04.

- Recomendações: 292 manter, 15 revisar, 0 rejeitar, 0 atenção humana explícita.
- Qualificações explícitas de cobertura parcial: 11.
- Cobertura binária continua significando presença de ao menos um critério associado; não significa cobertura completa de todos os ramos/cenários. Notas parciais não mudam o payload consumido por `metrics.py`.
- As decisões da v1 permanecem preservadas para proveniência. Consulte `consolidated-review-decisions-v2.md` para as alterações e `consolidated-review-decisions-v1.md` para o contexto integral das controvérsias.

## Como aprovar depois da validação humana

Esta aprovação cobre as 307 decisões da v2 vinculadas ao SHA-256 acima. A aprovação não altera a proveniência `ai_assisted_proposal`, não declara avaliação independente nem adjudicação. O gate permite agora abrir o mapa interno para conversão.

A revisão assistida ocorreu após a coleta; não representa avaliações independentes, consenso ou adjudicação. Nenhuma chamada Gemini foi realizada e nenhum resultado/corpus foi alterado.
