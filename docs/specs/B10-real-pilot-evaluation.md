# B10 — Piloto real e avaliação cega

- Status: piloto e avaliação semântica individual assistida concluídos offline; aprovação consolidada registrada em 2026-12-07 após a coleta.
- RF/T/S relacionados: RF-19/T19 e RF-20/T20.

## Objetivo e contexto

Executar o piloto exploratório definido no protocolo experimental usando o
executor B08 e até 12 chamadas reais Gemini, comparando zero-shot e few-shot
nas seis histórias de avaliação do corpus B02 congelado. Preservar respostas,
metadados, latência, tokens e falhas; preparar avaliação humana cega e reportar
somente métricas objetivas antes da revisão semântica humana.

## RF e backlog relacionados

- RF-19: execução reproduzível sobre dataset congelado, com proveniência,
  prompts, parâmetros e resultados preservados.
- RF-20: anotação humana, métricas estritas do gabarito e avaliação
  suplementar sem alterar o gabarito congelado.
- Backlog: B10, dependente de B02 congelada, B06 e executor B08.
- Protocolo: `docs/EXPERIMENT_PROTOCOL.md` v2.1.

## Escopo

- Validar manifesto, hashes, rubrica, aprovações e estado `frozen` das oito
  referências sem modificar o corpus.
- Validar a configuração Gemini efetiva, modelo e limites locais; confirmar no
  AI Studio a cota ativa do projeto e disponibilidade para o orçamento previsto.
- Executar até 12 combinações pareadas sequencialmente, sem retry automático,
  fallback, modelo alternativo ou substituição por FakeProvider.
- Para controlar RPM/TPM de forma conservadora, aplicar intervalo mínimo de 60
  segundos entre inícios de requisições Gemini, registrado no manifesto B08.
- Preservar o log append-only do B08 e criar anotações pendentes e material de
  avaliação cega que não revele a estratégia aos avaliadores; manter o
  mapeamento interno dos IDs cegos separado do material de avaliação.
- Calcular métricas objetivas, incluindo validade estrutural BDD, contagem de
  falhas, latência e tokens conhecidos. Métricas semânticas ficam N/A até
  revisão humana conforme o protocolo.

## Exclusões e salvaguardas

- Não editar corpus/gabaritos congelados nem o manifesto B02 durante B10.
- Não enviar chamada de inferência antes de todas as validações prévias,
  incluindo comprovação da cota gratuita ativa e suficiente no projeto.
- Não executar chamadas pagas, ultrapassar 12 chamadas, automatizar avaliações
  humanas ou tratar saídas do modelo como referência.
- Uma falha de validação interrompe as chamadas reais e deve ser registrada
  como pendência, sem retry ou troca de modelo.

## Critérios de aceite verificáveis

1. O validador de dataset confirma hashes/manifests, rubrica, revisão registrada
   e oito referências congeladas; o plano B08 lista 12 combinações e declara
   `inference_performed: false`.
2. Antes da primeira chamada, há evidência de que o modelo configurado está
   disponível no tier gratuito e que o limite ativo/restante do projeto cobre
   a execução dentro das autorizações. Se não houver evidência, B10 permanece
   bloqueada antes de qualquer chamada.
3. A execução usa mesmo modelo, schema e parâmetros de geração nas duas
   estratégias; as únicas diferenças intencionais são os exemplos few-shot.
   O artefato declara chamadas sequenciais com intervalo mínimo de 60 s. A
   auditoria offline encontrou um intervalo de timestamps de 59,740924 s,
   0,259076 s abaixo do declarado. O log original foi preservado; como ele não
   registra tempo monotônico no instante de invocação do provider, não é
   possível concluir se a chamada efetiva violou o intervalo.
4. Cada tentativa é preservada pelo executor, incluindo status, saída
   estruturada original quando disponível, modelo solicitado/observado,
   fingerprints de prompts/schema, configuração, latência, tokens conhecidos e
   falha sanitizada. Não há repetição automática.
5. O material cego permite avaliar respostas sem revelar estratégia e mantém
   uma chave interna separada que permite recuperar amostra, tentativa e
   estratégia.
6. Arquivos de anotação começam pendentes. Nenhuma decisão semântica ou
   aprovação humana é preenchida automaticamente. Exports deixam as métricas
   semânticas como N/A até a conclusão humana exigida pelo método aplicável.
7. Validador, testes de pesquisa e lint aplicável passam via `uv`; falhas,
   limitações ambientais e gates pendentes são relatados sem mascaramento.

## Dados, contrato e rastreabilidade

- Fonte congelada: `research/manifest.json`, versão do pacote 0.2.1 e conteúdo
  de gabarito 0.2.0; referências devem permanecer `frozen`.
- Executor: `research.experiments.cli` (`plan`, `run`, `resume`) e schemas em
  `research/experiments/`.
- Resultados: `research/experiments/runs/<experiment-id>/manifest.json` e
  `executions.jsonl`, append-only.
- Avaliação: `research/evaluation/`; arquivos pendentes não são resultado
  semântico. Chave de cegamento deve ficar separada do documento entregue às
  avaliadoras.
- Exports: `research/results/<experiment-id>.json`, `.csv` e `.md`.
- Pacote cego: `research/evaluation/blind/<experiment-id>/`; chave interna em
  `research/evaluation/internal/<experiment-id>.blind-map.json`.
- Identificador proposto para execução: `b10-pilot-b021-20261206`, a criar
  somente após passar os gates pré-execução.

## Segurança e observabilidade

Não exibir nem registrar chave Gemini, prompts/respostas integrais em logs de
diagnóstico, dados pessoais, mensagens brutas do SDK ou corpos HTTP de erro.
Preservar a resposta estruturada no artefato experimental protegido conforme
o executor B08. Tokens desconhecidos permanecem `null`. A execução não chama
ferramentas, não faz retry, não repara JSON e não troca de provedor/modelo.

## Testes e evidência

- Validador B02: `uv run --project apps/api python research/dataset_validation.py`.
- Plano offline: `PYTHONPATH=apps/api/src:. uv run --project apps/api python -m research.experiments.cli plan`.
- Testes: `uv run --project apps/api python -m pytest research/tests -q`.
- Lint de pesquisa: `uv run --project apps/api python -m ruff check research/experiments research/evaluation research/tests`.
- Os testes devem usar provedores fake determinísticos; nenhum teste pode
  realizar inferência real.
- Retomada offline B10: foram executados os comandos abaixo e Ruff sobre
  `research/experiments`, `research/evaluation` e `research/tests`.

  ```sh
  UV_OFFLINE=1 UV_CACHE_DIR=/private/tmp/reqai-uv-cache uv run --offline --project apps/api python -m pytest research/tests -q
  UV_OFFLINE=1 UV_CACHE_DIR=/private/tmp/reqai-uv-cache uv run --offline --project apps/api ruff check research/experiments research/evaluation research/tests
  ```

## Plano e estado

1. Fazer validação B02 e plano offline B08 — **concluídos**.
2. Confirmar configuração Gemini sem revelar segredo — **concluído**.
3. Evidência informada pela usuária: tier ativo `free` e modelo
   `gemini-3.5-flash-lite`; a documentação oficial confirma que este modelo
   lista tokens de entrada/saída sem cobrança no Free Tier. **Concluído para o
   gate de elegibilidade**. A cota dinâmica é aplicada pelo provedor; requests
   ficam sequenciais, com intervalo mínimo de 60 s e limite máximo de 12 no
   executor local. Qualquer rate limit é registrado e interrompe a rodada sem
   retry.
4. O manifesto e as 12 tentativas do piloto estão presentes. Esta retomada leu
   os artefatos localmente, gerou o relatório e o pacote cego, e não chamou o
   Gemini nem repetiu execuções.

## Evidência da retomada offline — 2026-12-06

- O log contém 12 tentativas: 11 concluídas e uma falha
  `LLM_OUTPUT_INCOMPLETE`; nenhuma tentativa está sem estado final. Conclusão:
  11/12 (91,7%). Latência: média 7.024,833 ms, mediana 4.662 ms, mínimo 3.403
  ms e máximo 35.010 ms. Tokens conhecidos: 25.360 de entrada e 16.730 de
  saída, total 42.090 em 11 tentativas; uma tentativa não tem contagem.
- Validade BDD estrutural: 24/24 critérios nas 11 respostas concluídas. É uma
  verificação de campos preenchidos, não um parser Gherkin nem uma avaliação de
  qualidade semântica.
- O único erro tem latência 5.241 ms, `max_output_tokens=2000` e tokens,
  `finish_reason` e status HTTP nulos. O adaptador associa o código ao estado
  `incomplete`; não há dados para determinar truncamento, cota ou outra causa.
- Não há status HTTP persistido no schema/evento. Nenhuma ocorrência 503 pode
  ser confirmada nem explicada usando estes artefatos.
- Foram gerados exports JSON/CSV/Markdown, um pacote cego com 11 respostas,
  cinco comparações pareadas e formulários sem decisões. O formulário de
  anotação legado previa duas avaliadoras; para o B10, vale o método individual
  assistido pós-coleta aprovado no adendo B12 v0.1.
  A correspondência entre IDs cegos, histórias, tentativas e estratégias está
  em arquivo separado.
- O CLI fecha o provider no mesmo event loop da execução, inclusive se a
  aquisição do lock diário falhar. O pacing de chamadas futuras usa relógio
  monotônico; os testes cobrem fechamento no caminho normal e no erro do lock.
- Testes offline: 43 passaram; Ruff passou. Os testes usam somente providers
  fake determinísticos e fixtures locais. Nenhuma chamada Gemini foi feita
  nesta retomada e o corpus B02 permaneceu inalterado.

## Fechamento da avaliação semântica — 2026-12-07

- A usuária aprovou explicitamente as 307 decisões técnicas v2, sem exceções,
  vinculadas ao SHA-256
  `2dc50b94f66ed1be0ea14b3e2719f1f1d66b0fdbb1a5f46b2177806a282c35a8`.
  O registro está em
  [`consolidated-approval-v2.json`](../../research/evaluation/reviews/b10-pilot-b021-20261206/consolidated-approval-v2.json).
- A aprovação permitiu a conversão de 11 avaliações de resposta e cinco
  comparações pareadas. A proveniência `ai_assisted_proposal` e o modo
  `single_human_ai_assisted_post_collection` foram preservados. Não há duas
  avaliações independentes, concordância interavaliadoras ou adjudicação.
- Resultados microagregados: ZERO_SHOT P=5/6, R=5/13, F1=10/19,
  critérios=7/26, regras=13/27, sustentação=5/11 e afirmações sem suporte=6/41.
  FEW_SHOT P=4/5, R=4/16, F1=8/21, critérios=11/34, regras=19/33,
  sustentação=11/13 e afirmações sem suporte=3/52. Validade BDD estrutural:
  24/24 no total.
- Líderes observados: ZERO_SHOT em precisão/recall/F1; FEW_SHOT em cobertura
  de critérios/regras, sustentação, menor taxa factual sem suporte, conclusão
  e latência; ZERO_SHOT em menor média de tokens conhecidos; empate em BDD.
  Não há teste de significância ou base para causalidade/generalização.
- Cinco pares: equivalência de issues 3/5, critérios 1/5, perguntas 3/5,
  riscos 5/5 e equivalência geral 1/5. Equivalência não é superioridade.
- Relatório, tabelas e gráficos finais estão em
  [`research/results`](../../research/results/b10-pilot-b021-20261206.md);
  síntese metodológica e limitações em
  [fechamento B12](B12-b10-semantic-closeout.md). O mapa foi revelado em
  arquivo separado somente depois da aprovação.

## Limitações remanescentes

- O intervalo efetivo entre invocações não pode ser reconstruído dos registros
  antigos. O executor atualizado usa relógio monotônico para limitar chamadas
  futuras; os dados B10 já existentes não foram corrigidos ou repetidos.
- O status HTTP 503 não pode ser investigado além da ausência desse campo no
  artefato B10. Não há evidência registrada para associá-lo à falha
  `LLM_OUTPUT_INCOMPLETE`.
- Inventário factual aprovado tem 93 proposições; atomicidade e exaustividade
  continuam como ameaça à validade da taxa factual. A rubrica e a avaliação
  têm proveniência assistida por IA e revisão humana única.
- Corpus pequeno e sintético, uma chamada por condição, ordem fixa e uma falha
  impedem conclusões causais ou generalização. BDD é estrutural; a cobertura de
  regras é presença de representação e não cobertura completa de cenários.

## Evidência de validação após aprovação

- `research.evaluation.assisted_review validate`: `approved`, hash v2 e
  contagens de 11 respostas, cinco pares e 307 decisões válidas.
- Suíte completa de pesquisa offline: 56 testes passaram; Ruff em
  `research/evaluation` e `research/tests` passou.
- Validador B02, schemas, exports JSON/CSV/Markdown, arquivo de pares e SVGs
  foram validados offline. `docs/academic/scripts/build_b10_artifacts.py
  --check` confere as tabelas e gráficos acadêmicos com os exports finais.
- Nenhuma chamada Gemini ou repetição; corpus B02 e
  `executions.jsonl` originais preservados.
