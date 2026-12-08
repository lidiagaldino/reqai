# B12 — Schema, auditoria e aprovação consolidada da revisão assistida v1.0

- **Estado:** tooling implementado; aprovação humana das classificações pendente.
- **Experimento:** `b10-pilot-b021-20261206`.
- **Dados coletados:** 2026-12-06.
- **Método semântico:** `b12-assisted-semantic-review-v0.1`, aprovado em 2026-12-07, após a coleta.
- **Procedimento operacional de aprovação:** v1.0, preparado em 2026-12-07, também após a coleta.
- **Proveniência:** todas as propostas mantêm `ai_assisted_proposal`.

## Objetivo e alteração posterior à coleta

Implementar schemas versionados para propostas e resultados individuais assistidos, comparações de
pares, decisões consolidadas e conjunto técnico cego; validar os formulários; convertê-los para os
formatos do avaliador apenas depois da aprovação explícita; e vincular essa decisão a um SHA-256.

O fluxo anterior descrevia aprovação humana item a item. A pedido explícito da usuária em 2026-12-07,
após a coleta de 2026-12-06, a v1.0 permite uma aprovação consolidada dos 307 valores recomendados,
com exceções itemizadas. Esta é uma mudança procedimental pós-coleta. Ela não muda a unidade nem as
definições das métricas B12 v0.1, não cria avaliações independentes, consenso ou adjudicação e não
representa a aprovação das classificações deste experimento.

## Escopo e exclusões

- Validar os 11 formulários de resposta, cinco formulários de pares e 307 decisões técnicas cegas
  (277 de respostas e afirmações; 30 de dimensões/diferenças de pares).
- Registrar em uma única decisão a aprovação do conjunto exato pelo SHA-256, permitindo exceções
  rastreáveis por `item_ref` e justificativa.
- Permitir exceções para decisões individuais, correspondências simétricas a partir de itens não
  pareados e resegmentação completa do inventário factual de uma resposta.
- Converter para `AssistedEvaluationAnnotation` e `AssistedPairAssessment` apenas após validar o
  registro aprovado e o hash. Só então o comando de conversão abre o mapeamento interno.
- Não alterar os formulários originais, o ZIP, o corpus/gabaritos congelados, o mapa, as tentativas,
  os exports operacionais ou os resultados B10. Nenhuma chamada Gemini é feita.
- Não preencher a aprovação humana enquanto aguarda confirmação explícita.

## Schemas e artefatos

Schemas estritos separados do schema legado em `research/evaluation/schemas/`:

- `assisted-response-review-v1.schema.json` e `assisted-pair-review-v1.schema.json`;
- `assisted-approval-v1.schema.json` e `assisted-review-set-v1.schema.json`;
- `assisted-evaluation-v1.schema.json` e `assisted-pair-assessment-v1.schema.json`.

O schema adjudicado legado permanece inalterado. A anotação final tem estado
`single_human_ai_assisted_approved`, modo `single_human_ai_assisted_post_collection`, proveniência
`ai_assisted_proposal`, pseudônimo/data e hash da decisão aprovada. Nenhum campo usa
`independently_reviewed` ou `adjudicated`.

## Auditoria cega e contagem factual

O conjunto técnico inclui valor da proposta, valor recomendado, decisão técnica, justificativa,
referências de origem e proveniência por item. Hashes de ZIP, packet/pares, formulários, manifesto,
referências B02, rubrica, protocolos, adendo, schemas versionados, módulos da ferramenta e deste
procedimento identificam as entradas e a implementação usadas. O mapa de cegamento não é fonte nem
entra no conjunto.

A convenção B12 v0.1 define a unidade factual como proposição atômica, verificável e não duplicada.
O pacote contém 93 linhas propostas; isso confirma a contagem da lista, não a atomicidade nem a
exaustividade. Os campos de caminho JSON e citação literal estão vazios nos formulários. O relatório
`factual-claims-audit.md` aponta itens que parecem combinar predicados e mostra o inventário completo.
Essas são questões técnicas de revisão, sem resegmentação automática ou taxa calculada. Se a usuária
alterar a segmentação, uma exceção `B10-Rxxx/factual_claims/inventory` deve conter a lista final
completa daquela resposta. Depois, a avaliação usará somente a lista aprovada.

O documento `controversial-points.md` traz a história/contexto originais e a resposta Gemini completa
dos itens destacados R001-C2, R009-C3, R003-C1, R007-C2, R008-C1 e R011-C1/C3, além do ponto
relacionado R002-C3 identificado na revisão, junto da proposta, recomendação, afirmação factual
relacionada e justificativa técnica. IDs permanecem cegos.

## Aprovação humana consolidada

O registro atual em `research/evaluation/reviews/b10-pilot-b021-20261206/consolidated-approval-v1.json`
está `pending_human_approval`, sem decisão, identidade, data ou exceções. O Markdown homônimo resume
o escopo e explica como registrar a aprovação depois de a usuária confirmar explicitamente.

Uma aprovação `approve_all` confirma as recomendações técnicas e todos os valores finais do conjunto
hasheado de uma vez. `approve_with_exceptions` confirma o restante e permite exceções com valor final e
justificativa. Um novo match a partir de item não pareado requer duas exceções simétricas para que o
pareamento continue um a um. Para resegmentar afirmações, use uma exceção de inventário completa, sem
combinar com exceções individuais de afirmações da mesma resposta. Valores que quebrem cobertura,
IDs, cardinalidade, tipos ou correspondência um a um serão rejeitados pelo validador.

O SHA-256 liga a aprovação ao arquivo canônico `technical-review-set-v1.json`. Qualquer mudança nas
propostas ou nas fontes requer novo conjunto/hash e torna inválida uma aprovação anterior. Calcular ou
copiar o hash não registra aprovação. O gate de conversão valida tudo antes de ler o mapa.

## Critérios de aceite e evidência

1. Os 11 formulários e cinco pares validam nos schemas versionados e permanecem pendentes.
2. O conjunto tem 307 IDs únicos: 277 de resposta e 30 de par; valores e IDs coincidem com os
   formulários sem decisões humanas.
3. Os hashes de fontes conferem e o hash do conjunto é reproduzível.
4. Validação/revisão não abre o mapa; a conversão recusa com aprovação pendente.
5. Testes de fixture validam conversão, exceções simétricas e substituição de inventário sem escrever
   aprovação ou dados sintéticos nos arquivos oficiais.
6. Métricas semânticas e a revelação das estratégias permanecem pendentes até aprovação explícita.
7. Testes são offline; nenhuma chamada Gemini ocorre.

Comandos executados offline:

```sh
PYTHONPATH=apps/api/src:. UV_OFFLINE=1 UV_CACHE_DIR=/private/tmp/reqai-uv-cache \
  uv run --offline --project apps/api python -m research.evaluation.assisted_review validate
UV_OFFLINE=1 UV_CACHE_DIR=/private/tmp/reqai-uv-cache \
  uv run --offline --project apps/api python -m pytest research/tests/test_assisted_review.py -q
UV_OFFLINE=1 UV_CACHE_DIR=/private/tmp/reqai-uv-cache \
  uv run --offline --project apps/api ruff check research/evaluation research/tests
```

## Pendência

Aguardam-se a validação e aprovação humana explícitas do conjunto e de eventuais exceções, vinculadas
ao hash atual. Não há classificação humana registrada. Após essa confirmação, a próxima etapa será
validar o registro, revelar o mapeamento e gerar os exports semânticos e a comparação pareada B10/B12.
