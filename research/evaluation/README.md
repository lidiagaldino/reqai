# Avaliação humana B08

Este README descreve o protocolo-base versionado antes do piloto. Para a
avaliação semântica específica do B10 `b10-pilot-b021-20261206`, aplica-se o
adendo pós-coleta B12 v0.1 aprovado em 2026-12-07: uma revisão humana individual
assistida por IA, sem segunda avaliação independente, adjudicação ou alegação
de concordância. O adendo não altera o protocolo geral nem o schema legado.
O procedimento operacional B12 v1.0 permite uma aprovação humana consolidada,
vinculada ao hash do conjunto, com exceções itemizadas; não exige 307 confirmações
separadas. A aprovação metodológica não aprova as classificações. O registro B10
continua pendente; não use o fluxo legado de adjudicação como se tivesse sido
executado.

`models.py` e `annotation.schema.json` definem a anotação de uma execução. Use somente saídas Gemini concluídas. A CLI `init` ignora resultados fake, falhas e tentativas interrompidas; ela recusa sobrescrever um arquivo que alguém já esteja revisando.

## Revisão semântica

1. Duas pessoas comparam cada resultado com a referência B02 de forma independente. Se necessário, duplique o arquivo pendente para as anotações de trabalho individuais; mantenha identificadores pseudônimos.
2. Compare as decisões por história e estratégia. Um match significa equivalência de conceito e evidência suficiente; cada item esperado e cada item gerado pode participar de no máximo um match. Registre os restantes nas listas `unmatched_*`.
3. Para cada regra de referência, marque cobertura listando os IDs dos critérios gerados que a atendem; lista vazia significa não coberta. Para cada critério gerado, marque se está sustentado ou explicitamente rotulado como hipótese.
4. Conte afirmações factuais revisadas e quantas não têm suporte na entrada/referência. Uma duplicata não é TP adicional. Se a divergência for material, uma terceira pessoa adjudica.
5. Na linha final de consenso, use `review_status: "adjudicated"`, duas `reviewer_refs` distintas e `adjudicator_ref`. Preencha todas as decisões e as duas contagens de afirmações; não inclua nomes, e-mails nem notas pessoais.

No protocolo-base, `review_status: "independently_reviewed"` registra uma
avaliação individual, mas não alimenta métricas. Apenas uma linha final
adjudicada por `attempt_id` é aceita pelo export legado. Para B10, o fluxo
assistido pós-coleta é representado pelos schemas e pelo conversor versionados
em B12 v1.0; ele exige aprovação humana consolidada vinculada ao hash e não
declara avaliações independentes nem adjudicação.

## Definições

- Precisão, recall e F1: achados de problema pareados um-a-um por equivalência semântica humana; itens gerados sem match são FP e referências sem match são FN.
- Cobertura de critérios de aceite: critérios de referência pareados por equivalência / total de critérios de referência.
- Cobertura de regra de referência: regras explícitas associadas a ao menos um critério gerado / total de regras explícitas. É uma medida binária de presença de representação; não prova que todos os ramos, limites ou cenários da regra foram cobertos. Qualifique casos parciais em nota separada, sem alterar o numerador/denominador.
- Sustentação de critério: critérios gerados julgados sustentados ou explicitamente hipotéticos / critérios gerados.
- Validade BDD: critérios com `given`, `when` e `then` preenchidos / critérios gerados. É uma verificação estrutural, não um parser Gherkin.
- Taxa de alucinação: afirmações factuais julgadas sem suporte / afirmações factuais revisadas.

Todo valor exportado leva numerador e denominador. Zero no denominador gera `null`/`N/A`. No fluxo legado, métricas semânticas aguardam adjudicação. No B10, permanecem `N/A` até a aprovação humana do conjunto prevista no adendo B12 e no procedimento v1.0; validade BDD pode ser calculada estruturalmente a partir de uma resposta real validada. Fake nunca entra nos indicadores de desempenho.

## Achados adicionais fora do gabarito estrito

O pareamento estrito usa somente a versão B02 congelada. Um achado gerado sem
match continua em `unmatched_generated_issue_ids` e, portanto, conta como FP
nas métricas estritas. Nunca remova um achado válido dessa lista para elevar
precisão ou F1.

Depois da revisão estrita, duas revisoras podem avaliar cada ID não pareado e
registrar `additional_finding_reviews` com evidência literal e justificativa.
Use `semantically_valid_additional` para um conceito sustentado que o gabarito
congelado não contém, `unsupported_or_invalid` para conteúdo sem suporte ou
incorreto, e `duplicate` para repetição de conceito já coberto. Uma terceira
pessoa adjudica; `supplementary_review_status` só pode ser `adjudicated` se
cada ID não pareado tiver exatamente uma decisão e a anotação principal também
estiver adjudicada.

Os exports mostram a proporção suplementar separada. Essa proporção não altera
TP, FP, FN, precisão, recall, F1 ou cobertura estritos. Reporte-a com
numerador/denominador e mantenha N/A se a revisão suplementar estiver pendente
ou sem itens. Para incorporar descobertas ao gabarito, crie uma nova versão
B02, revise-a humanamente, atualize hashes e congele antes de um novo
experimento. Preserve a métrica estrita da versão anterior.

## Pacote cego B10

Para preparar material a partir de um experimento já executado, sem inferência,
use:

```sh
PYTHONPATH="apps/api/src:." uv run --offline --project apps/api python -m research.evaluation.cli blind \
  --experiment-id b10-pilot-b021-20261206
```

O comando considera somente respostas reais concluídas e não sobrescreve um
pacote ou mapeamento já existente. O pacote `research/evaluation/blind/<id>/`
contém `packet.json` sem estratégia/ID de tentativa, `pairs.jsonl` com pares
completos ordenados por IDs cegos e formulários pendentes para duas avaliações
independentes. Os formulários de resposta são separados dos formulários de
comparação entre pares. Os campos começam sem decisões; gerar o pacote não
preenche avaliações nem métricas.

A chave entre IDs cegos, tentativas, histórias e estratégias fica em
`research/evaluation/internal/<id>.blind-map.json`, fora do pacote para
avaliadores. Não distribua esse arquivo antes de encerrar a revisão cega. Para
B10, o pacote contém 11 respostas válidas e cinco pares completos; a resposta
válida sem par continua disponível para avaliação individual, mas não integra a
comparação semântica pareada.

O relatório operacional é exportado em JSON, CSV e Markdown por `export`. Ele
inclui tentativas, estados, latência, tokens conhecidos, intervalos entre
inícios, falhas e validade estrutural BDD. Precisão, recall, F1, cobertura
semântica, sustentação e alucinação permanecem N/A até o encerramento humano
conforme o protocolo vigente ou um adendo explicitamente aprovado.

## Propostas assistidas B10 — somente auditoria e preparação

O ZIP `packages/reqai-avaliacao-assistida.zip` contém propostas
`ai_assisted_proposal` para as 11 respostas válidas e cinco pares.
`proposal_audit.py` confere IDs, referências, cobertura estrutural, aritmética
das propostas e correspondência dos conteúdos com o log, sem ler o mapa interno
nem declarar acertos semânticos. Os resultados e formulários pendentes ficam em
`reviews/b10-pilot-b021-20261206/`.

A auditoria mecânica não promove propostas a anotações humanas. O schema legado
continua inalterado; schemas próprios para revisão individual assistida e pares
foram implementados em B12 v1.0. A mudança metodológica pós-coleta foi aprovada em
[`B12-assisted-semantic-review-v0.1.md`](../../docs/specs/B12-assisted-semantic-review-v0.1.md),
com registro em `reviews/b10-pilot-b021-20261206/human-approval/method-approval-record.json`.
O procedimento operacional v1.0 permite aprovar o conjunto completo de 307
decisões por um SHA-256 e registrar exceções itemizadas; não exige 307 confirmações
separadas. A aprovação das classificações continua pendente. Não use `blind-map.json`
antes da aprovação explícita e validação do conjunto. Não altere packet, referências
congeladas, log ou exports operacionais ao revisar.

O formulário de decisão metodológica está em
`reviews/b10-pilot-b021-20261206/human-approval/method-approval-template.md`.
Essa aprovação metodológica é separada da aprovação das classificações. O procedimento
consolidado, com aprovação única pelo hash e exceções
itemizadas, está descrito em
[`B12-assisted-review-tooling-v1.0.md`](../../docs/specs/B12-assisted-review-tooling-v1.0.md).

### Revisão assistida consolidada B10 — estado pendente

O conjunto `technical-review-set-v1.json` preserva a primeira revisão técnica
cega. A versão vigente para revisão consolidada é
`technical-review-set-v2.json`, com os mesmos 307 IDs (277 de respostas/afirmações
e 30 de pares), proveniência `ai_assisted_proposal`, lineage hash para v1 e notas
separadas de cobertura parcial. `technical-review-set-v2.sha256` vincula a
aprovação pendente a essa revisão. O registro ativo está em
`consolidated-approval-v2.md`/`.json`; o registro v1 permanece como histórico.
As exceções R001/R009 sobre o limite de 30 dias e o match simétrico R007-C2/C02
estão detalhados em `consolidated-review-decisions-v2.md`.
`consolidated-review-decisions-v1.md` preserva o texto integral das 18
controvérsias na revisão anterior.
`factual-claims-audit.md` registra que 93 linhas propostas não provam, por si,
uma segmentação factual atômica/exaustiva; resegmentação é possível via exceção
de inventário completa por resposta.

A métrica de cobertura de regra continua binária: uma lista não vazia de critérios
associados significa que a regra está representada, não que todos os ramos e
cenários foram testados. Qualificações parciais da v2 são metadados de revisão,
fora dos numeradores/denominadores de `metrics.py`.

Valide sem abrir o mapa:

```sh
PYTHONPATH="apps/api/src:." UV_OFFLINE=1 UV_CACHE_DIR=/private/tmp/reqai-uv-cache \
  uv run --offline --project apps/api python -m research.evaluation.assisted_review validate
```

O comando `validate` valida a v2 sem abrir o mapa. O comando `convert` recusa estado pendente e só lê o mapa depois de validar a
aprovação explícita e o SHA-256. Nenhuma classificação humana está registrada e
nenhuma métrica semântica final foi calculada.

Para reproduzir a auditoria e recriar formulários apenas quando a pasta de
revisão estiver vazia:

```sh
PYTHONPATH="apps/api/src:." UV_OFFLINE=1 UV_CACHE_DIR=/private/tmp/reqai-uv-cache \
uv run --offline --project apps/api python -m research.evaluation.proposal_audit \
  --package research/evaluation/packages/reqai-avaliacao-assistida.zip \
  --output-dir research/evaluation/reviews/b10-pilot-b021-20261206 \
  --prepare-forms
```
