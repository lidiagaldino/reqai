# Pesquisa do ReqAI

Os artefatos B02 são sintéticos e locais. O pacote congelado é 0.2.1 e preserva o conteúdo dos gabaritos 0.2.0, os dois exemplos dev, as seis histórias de avaliação e sua distribuição. As oito referências mantêm `revision_provenance=ai_assisted_proposal` e foram aprovadas por uma revisora humana pseudônima com rubrica 1.0. O manifesto registra a modalidade individual e as limitações: não houve segunda avaliadora, medida de concordância ou adjudicação. As aprovações da versão 0.1.4 foram invalidadas. O corpus permanece `frozen`; as execuções B10 são artefatos separados e não alteram o corpus.

Valide schemas, rubrica versionada, proveniência, referências, citações literais, distribuição e SHA-256 sem inferência:

```sh
uv run --project apps/api python research/dataset_validation.py
uv run --project apps/api python -m pytest research/tests
```

O validador usa as dependências locais da API (Pydantic), não importa provedor LLM e não acessa rede. O manifesto protege `annotations/quality-rubric-v1.md` e exige que sua versão coincida com a dos oito gabaritos. Uma alteração em qualquer artefato com hash exige atualizar `manifest.json` e a versão do corpus. A revisão humana descrita em `annotations/annotation-protocol.md` continua obrigatória antes de qualquer execução experimental.

## B08 — executor e avaliação

A CLI usa `LLMProvider`, `AnalysisResult`, o prompt/schema e `GeminiProvider` da B06. E1 (`ZERO_SHOT`) e E2 (`FEW_SHOT`) usam o mesmo modelo e parâmetros; E2 inclui somente os exemplos dev e seus gabaritos de referência. Para runs Gemini, o manifesto declara o intervalo mínimo de 60 segundos e o executor o mede com relógio monotônico. Ao retomar em outro processo, espera um intervalo completo porque o timestamp monotônico anterior não pode ser recuperado. `plan` valida e lista as 12 combinações sem criar cliente nem chamar rede:

```sh
PYTHONPATH="apps/api/src:." uv run --project apps/api python -m research.experiments.cli plan
```

Para validar o executor com o fake determinístico (não é dado de pesquisa nem produz métricas de desempenho):

```sh
PYTHONPATH="apps/api/src:." uv run --project apps/api python -m research.experiments.cli run \
  --experiment-id fake-check-001 --provider fake --max-calls 2
```

As execuções e o manifesto ficam em `research/experiments/runs/<experiment-id>/`. `executions.jsonl` é append-only: cada chamada grava um evento `started` antes do provider e depois um estado final. Ao retomar, uma tentativa sem estado final é marcada como `EXPERIMENT_INTERRUPTED`; falhas não são repetidas implicitamente, e um rate limit encerra a rodada. A opção `--retry-failed` registra uma nova tentativa. O CLI fecha o provider no mesmo event loop da execução, inclusive se a aquisição do lock falhar. Os logs contêm IDs, estratégia, status, latência, tokens conhecidos e código de erro, sem textos, respostas ou mensagens do SDK.

### Preparação para uma execução Gemini futura

O corpus atual está `frozen`, o que satisfaz o gate de referência. Isso não autoriza uma chamada Gemini. Antes do piloto, as pessoas responsáveis ainda devem revisar termos/política da Gemini e aprovar modelo, limite de chamadas/tokens e execução real. Só então configurar `apps/api/.env` (ou variáveis de ambiente do processo):

```dotenv
LLM_MODE=gemini
GEMINI_API_KEY=<chave privada do projeto>
GEMINI_MODEL=gemini-3.5-flash-lite
MAX_CALLS_PER_DAY=12
MAX_OUTPUT_TOKENS=2000
ANALYSIS_TIMEOUT_SECONDS=60
```

Com autorização explícita para realizar as 12 chamadas planejadas (ou um limite par menor por invocação):

```sh
PYTHONPATH="apps/api/src:." uv run --project apps/api python -m research.experiments.cli run \
  --experiment-id b08-pilot-v1 --provider gemini --max-calls 12 --confirm-real
```

`--max-calls` limita novas chamadas naquela invocação; para continuar após interrupção/rate limit, use o mesmo `experiment-id`, modelo, parâmetros e hash de dados. Uma falha não é repetida automaticamente. `--retry-failed` deve ser adicionado somente para autorizar nova tentativa das combinações que falharam; a tentativa original permanece preservada. A CLI verifica orçamento par por invocação, contabiliza tentativas iniciadas (inclusive falhas/interrupções) por dia UTC nos registros locais e serializa execuções Gemini para respeitar `MAX_CALLS_PER_DAY`. Runs Gemini têm intervalo mínimo de 60 s entre requisições; um rate limit recebido é preservado e interrompe a rodada sem retry automático. O limite local e o intervalo não substituem os limites efetivos do projeto Gemini.

### Revisão humana e exports

Depois de haver execuções Gemini concluídas, inicialize o arquivo pendente de anotação. Duas pessoas devem comparar as saídas independentemente e registrar decisões; as equivalências finais devem ser adjudicadas antes de `review_status` ser alterado para `adjudicated`. Use referências pseudônimas no lugar de dados pessoais.

```sh
PYTHONPATH="apps/api/src:." uv run --project apps/api python -m research.evaluation.cli init \
  --experiment-id b08-pilot-v1
# Revisar research/evaluation/b08-pilot-v1.annotations.jsonl conforme o schema Pydantic.
PYTHONPATH="apps/api/src:." uv run --project apps/api python -m research.evaluation.cli export \
  --experiment-id b08-pilot-v1
```

O arquivo contém, por execução, pareamentos semânticos um-a-um de achados e critérios, itens gerados/esperados sem pareamento, cobertura das regras explícitas, revisão de sustentação dos critérios e contagens humanas de afirmações factuais/alucinações. Uma anotação adjudicada exige duas referências de revisores, uma referência de adjudicação e decisão completa de cada lista. Sem revisão completa, a CLI mantém as métricas semânticas como `N/A`; denominador zero também resulta em `N/A`. As métricas incluem precisão/recall/F1 dos achados, cobertura de critérios e regras, sustentação dos critérios, validade estrutural BDD e taxa de alucinação. Validade BDD verifica apenas Dado/Quando/Então preenchidos, sem alegar parsing Gherkin.

Os exports `research/results/<experiment-id>.json`, `.csv` e `.md` preservam proveniência, saídas estruturadas e métricas operacionais. O relatório sempre mostra as 12 combinações planejadas; as que não rodaram ficam como `N/A`. Resultados fake são identificados e excluídos de todas as métricas de desempenho. Métricas semânticas dependem de adjudicação humana e não são inferidas automaticamente.

### Artefatos B10 disponíveis

`b10-pilot-b021-20261206` já possui manifesto e log append-only. A exportação
offline está em `research/results/`; o pacote cego com 11 respostas elegíveis,
cinco pares completos e formulários pendentes está em
`research/evaluation/blind/b10-pilot-b021-20261206/`. O mapeamento que revela
tentativa, história e estratégia fica separado em
`research/evaluation/internal/b10-pilot-b021-20261206.blind-map.json`.

Os horários UTC registrados mostram um intervalo mínimo de 59,740924 s entre
dois inícios, 0,259076 s abaixo dos 60 s declarados no manifesto. Isso é uma
diferença entre timestamps de parede; o instante monotônico de chamada ao
provider não foi persistido e a causa não pode ser determinada retroativamente.
O log também não persiste status HTTP; portanto, uma ocorrência 503 não pode ser
confirmada nesses artefatos. A falha `LLM_OUTPUT_INCOMPLETE` é explicada apenas
pelo status `incomplete` mapeado pelo adaptador; finish reason e tokens dessa
tentativa são desconhecidos. Nenhuma chamada foi feita durante esta retomada.

### Revisão semântica assistida B10/B12

O método individual assistido por IA foi aprovado após a coleta. A ferramenta
versionada em [`B12-assisted-review-tooling-v1.0.md`](../docs/specs/B12-assisted-review-tooling-v1.0.md)
valida os 11 formulários e cinco pares, conserva 307 propostas cegas com
proveniência `ai_assisted_proposal` e gera aprovação pendente vinculada por SHA-256.
Uma aprovação humana do conjunto completo é suficiente; exceções são registradas
por item e alterações da segmentação factual usam uma exceção de inventário.
O registro continua pendente. Validação não abre o mapa; conversão só poderá
abri-lo após aprovação explícita. Semântica, comparações finais e métricas por
estratégia seguem N/A até esse gate.

Testes da pesquisa e do runner, sem rede externa:

```sh
uv run --project apps/api python -m pytest research/tests -q
uv run --project apps/api python -m ruff check research/experiments research/evaluation research/tests
```
