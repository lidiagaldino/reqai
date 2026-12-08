# Aprovação humana consolidada — B10/B12

Experimento: `b10-pilot-b021-20261206`  
Método: `b12-assisted-semantic-review-v0.1` (aprovado após a coleta)  
Conjunto técnico cego: `technical-review-set-v1.json`  
SHA-256: `eeceeb84bdc50e39f2f3bd841d9907bcfde9efa326df10f2b9a46bdde4fa0979`

## Escopo da aprovação

Este registro permite aprovar o conjunto inteiro em uma única decisão, ligado ao hash acima. Não exige 307 confirmações. A aprovação abrange as recomendações técnicas e valores finais dos 277 itens de resposta/afirmação e 30 dimensões/diferenças de pares. Exceções devem ser registradas individualmente com `item_ref`, valor final e justificativa. Um match criado a partir de itens não pareados exige exceções simétricas para o ID gerado e o esperado. Para alterar a segmentação factual, use uma exceção de inventário por resposta, sem combiná-la com exceções de afirmações individuais dessa mesma resposta. Os demais itens são aprovados como aparecem no conjunto hasheado.

O conjunto tem proveniência `ai_assisted_proposal`; a revisão foi assistida por IA e ocorreu após a coleta. Uma aprovação consolidada não significa avaliações independentes, consenso ou adjudicação. A aprovação metodológica anterior não equivale a esta aprovação de classificações.

## Estado atual

**PENDENTE — nenhuma aprovação humana de classificações foi registrada.** Os campos de aprovação em `consolidated-approval-v1.json` permanecem vazios. O hash apenas identifica o conjunto revisado e não representa aprovação.

## Conteúdo revisado

- Decisões totais: 307 (277 de resposta e 30 de par).
- Recomendações técnicas: 289 manter, 16 revisar, 0 rejeitar e 2 requerem atenção explícita.
- Inventário factual proposto: 93 afirmações; atomicidade e exaustividade continuam pendentes de validação humana. Consulte `factual-claims-audit.md`.
- Pontos controversos com texto original, resposta Gemini, classificação e justificativa: `controversial-points.md`.
- Proveniência, fontes congeladas e referências cegas por item: `technical-review-set-v1.json`.

## Como registrar a decisão quando houver confirmação explícita

Para aprovar em conjunto, confirme explicitamente que aprova as 307 decisões deste experimento e cite o SHA-256 acima. Para exceções, liste cada `item_ref`, valor final e justificativa na mesma confirmação; não é preciso confirmar os demais itens um por um.

1. Escolha `approve_all` ou `approve_with_exceptions` no registro JSON.
2. Mantenha `review_set_sha256` exatamente igual ao hash acima.
3. Para alterar o valor de uma decisão, use o `item_ref` do conjunto e justifique. Para resegmentar fatos, use `B10-Rxxx/factual_claims/inventory` com a lista final completa daquela resposta. Não altere o conjunto hasheado.
4. Registre `approval_source: explicit_user_confirmation`, pseudônimo do revisor e data somente após confirmação humana explícita.
5. A conversão e revelação do mapa continuam bloqueadas até esse registro validado.

Nenhum campo foi preenchido em nome da usuária.
