# B08 — Executor de experimentos e métricas

## Objetivo

Entregar uma CLI Python reproduzível para executar e avaliar a comparação exploratória zero-shot/few-shot prevista em `docs/EXPERIMENT_PROTOCOL.md`, usando os seis itens de avaliação e os gabaritos humanos da B02. O executor reutiliza o contrato Pydantic, a porta `LLMProvider`, o prompt operacional e o adaptador Gemini da B06. Nenhuma inferência será iniciada durante esta implementação.

## Rastreabilidade

- Backlog: B08, dependências B02 e B06.
- Requisitos: RF-19 (executor/manifesto/falhas) e RF-20 (avaliação e relatório).
- Testes: T19 (integridade do corpus/execuções) e T20 (métricas e relatório), conforme `docs/TEST_PLAN.md`.
- Referências: `docs/EXPERIMENT_PROTOCOL.md`, `docs/AI_ENGINE_SPEC.md`, `research/manifest.json` e `research/annotations/annotation-protocol.md`.

## Escopo

- Carregar e validar o bundle B02, exigir a separação dos dois exemplos `dev` e seis itens `evaluation`, e registrar hashes/versionamento de dataset, gabaritos, schema, prompt e configuração.
- Oferecer CLI para planejar, executar e retomar as 12 combinações previstas (6 histórias × zero-shot/few-shot), serializando chamadas pelo mesmo modelo Gemini/configuração.
- Produzir exemplos few-shot a partir exclusivamente dos dois exemplos dev e seus gabaritos humanos. Zero-shot não recebe exemplos. Ambos usam a mesma saída `AnalysisResult`, schema e rubrica B06.
- Persistir cada tentativa com estratégia, prompt/modelo/configuração, ordem, timestamps, latência, tokens nulos quando indisponíveis, resultado Pydantic serializado ou código de falha sanitizado. Não incluir chave, texto bruto de exceções ou dados pessoais.
- Retomar sem sobrescrever tentativas concluídas nem repetir falhas automaticamente; rate limit interrompe a sequência e deixa combinações pendentes para retomada explícita. Retentativa manual recebe número/tentativa próprios e fica auditável.
- Fornecer anotação humana da equivalência semântica um-para-um entre resultados e gabarito, sem similaridade automática como decisão. Calcular métricas somente sobre decisões humanas completas; denominador zero ou anotação pendente resulta em `null`/`N/A`, nunca zero fabricado.
- Consolidar por história, categoria e estratégia; exportar JSON, CSV e relatório Markdown com denominadores, falhas, limitações, proveniência e estado da revisão humana.
- Exercitar CLI e métricas com provedores fakes em testes, sem chamar Gemini.

## Fora de escopo

- Executar piloto ou qualquer inferência Gemini nesta tarefa, provisionar chave, aprovar orçamento/limites, ou congelar/aprovar o corpus em nome das pessoas revisoras.
- Alterar dataset/gabaritos B02, motor/runtime da aplicação, contratos REST ou frontend.
- Fazer avaliação semântica automática, afirmar eficácia causal/significância estatística ou preencher resultados sem uma execução real e revisão humana.
- Retry automático, paralelismo de chamadas, custo estimado sem tarifa conhecida, novos modelos, pipeline multi-etapas ou funções de B09/B10.

## Decisões técnicas e dados

1. **Fronteiras:** o código de experimentação fica em `research/experiments/`; importará a aplicação via `PYTHONPATH=apps/api/src`, usando `LLMProvider`, `LLMGenerationConfig`, `AnalysisResult`, `GeminiProvider`, `analysis_system_prompt()` e schema existentes. Adaptação de estratégia/dataset será local à CLI, sem duplicar domínio nem gravar análises no banco de produção.
2. **Estratégias pareadas:** para cada amostra de avaliação, E1 e E2 recebem os mesmos campos e ordem pré-registrada, o mesmo `GEMINI_MODEL`, timeout e `max_output_tokens`. A única variável intencional é a presença dos dois pares dev no prompt E2. Cada execução inclui hash do prompt final e hash/schema B06.
3. **Dataset:** antes de chamadas reais, manifesto e as oito revisões precisam estar `frozen`, com hashes válidos. O estado atual `approved` não satisfaz este gate. Os dados de avaliação nunca são incluídos nos exemplos. Execução fake só valida a mecânica e é marcada `is_fake=true`; ela não alimenta métricas de desempenho e não será publicada como execução real.
4. **Reprodutibilidade:** manifesto de execução imutável contém ID, data UTC, IDs/versão/hashes B02, modelo solicitado/observado, versão/hash do prompt por estratégia, schema, parâmetros, seed/ordem quando aplicável, versão Python/CLI e `is_fake`. Respostas válidas são os objetos estruturados devolvidos pelo provider; falhas guardam apenas categoria/código sanitizado. Resultados usam JSONL append-only e gravação atômica dos exports.
5. **Saída e avaliação:** cada anotação humana refere `experiment_id`, `sample_id`, estratégia e tentativa, declara status/revisor pseudônimo e mapeamentos unívocos previstos↔gerados por tipo. Itens não pareados são FP ou FN após decisão humana; duplicatas não geram TP extra. Achados e critérios têm decisões separadas. Nenhuma equivalência será inferida por texto/similaridade.
6. **Métricas:** precisão, recall e F1 de problemas são microagregados a partir dos mapeamentos humanos; cobertura de regras/critérios de referência, validade BDD e taxa de alucinação seguem as definições do protocolo. Denominadores e numeradores sempre acompanham métricas. Critérios `INFERRED`/`SUGGESTED` são avaliados quanto à sustentação/hipótese, sem virar regra aprovada. Relatório mantém falhas explícitas e análise de sensibilidade considerando execução falha como ausência de achados. Resultados vazios são `N/A`.
7. **Retomada e limite diário:** a chave lógica de combinação é `(dataset_hash, sample_id, strategy, model, prompt_hash, schema_hash)`. Eventos `started` são sincronizados em disco antes da chamada; processo interrompido vira falha `EXPERIMENT_INTERRUPTED` ao retomar. Conclusões são ignoradas por padrão. Falhas também não são repetidas automaticamente; opção explícita de retry cria nova tentativa. HTTP 429 registra rate limit e encerra a rodada sem loop/backoff automático. Um lock local serializa CLIs Gemini e o limite diário conta tentativas iniciadas (inclusive falhas/interrupções) nos registros locais UTC.
8. **Observabilidade e privacidade:** logs estruturados contêm `experiment_id`, `sample_id`, `strategy`, status, latência, contagens de tokens quando conhecidas e código de erro. Não logar conteúdo de história, prompt completo, saída, chave ou mensagem do SDK. Tokens ausentes permanecem `null`, distintos de zero.

## Estrutura prevista

```text
research/
  experiments/       # CLI, modelos de execução, runner e versões/configuração de prompt
  evaluation/        # schema/modelos de anotação, CLI de avaliação e métricas
  results/           # exports por experiment_id; vazio até execução explicitamente autorizada
  tests/             # validação de CLI, retomada, avaliação e métricas
```

Os artefatos B02 atuais em `research/datasets/` e `research/annotations/` permanecem como fonte de entrada, não são copiados nem alterados.

## Interfaces e comandos previstos

- `python -m research.experiments.cli plan`: validar gates e mostrar o plano pareado sem inferência.
- `python -m research.experiments.cli run --provider fake|gemini --experiment-id ...`: fake apenas valida execução e fica fora das métricas; Gemini requer manifesto B02 congelado, credencial/configuração e confirmação explícita de execução/limite.
- `python -m research.experiments.cli resume --experiment-id ...`: carregar manifesto/JSONL existente, pular combinações concluídas e manter falhas registradas; somente `--retry-failed` cria tentativa nova.
- `python -m research.evaluation.cli --experiment-id ...`: validar anotações humanas e gerar JSON/CSV/Markdown, com métricas `N/A` se não houver revisão completa.

Os nomes finais dos subcomandos podem seguir o estilo existente, mantendo todos os gates e sem executar experimentos reais por padrão.

## Critérios de aceite

- [x] A CLI verifica os hashes e invariantes B02 e detecta dataset/gabarito não congelado antes de execução real.
- [x] `plan` lista exatamente seis histórias, duas estratégias e 12 pares, sem acessar rede ou produzir métricas.
- [x] E1/E2 usam a mesma configuração e contrato B06; E2 só utiliza dev/gabaritos e ambos têm prompt hash registrado.
- [x] Resultados registram versão, parâmetros, ordem, status/falha sanitizada, latência e tokens (ou `null`), preservando saídas estruturadas.
- [x] Retomada pula conclusões e falhas por padrão, cria histórico explícito de tentativas manuais e interrompe em rate limit sem retry automático.
- [x] O validador da avaliação humana impede que mapeamentos incompletos/duplicados gerem métricas e mantém equivalência semântica como julgamento humano.
- [x] Métricas testam fixtures determinísticas, denominadores zero, falhas, duplicatas, agregações e estado `N/A` sem inventar resultados.
- [x] JSON, CSV e Markdown expõem numeradores, denominadores, categoria/história/estratégia, falhas, limites e sinalização de fake; results não contém métricas Gemini antes de execução/anotação reais.
- [x] Exports incluem as 12 combinações planejadas; ausências ficam `N/A` e retries não duplicam a linha de consolidação por história/estratégia.
- [x] Testes FakeProvider cobrem fluxo, persistência, retomada, rate limit e cálculo; Ruff passa. Nenhuma chamada real é executada.
- [x] Backlog, README de pesquisa e instruções dos agentes refletem B08 sem afirmar execução do piloto.

## Segurança e limites

Chave Gemini somente em variável server-side/backend e nunca na saída CLI/log/manifesto. Execução real exige `--confirm-real`, dataset com status congelado, provider Gemini, limite explícito de chamadas/tokens e usuário autoriza a inferência; sem essas condições abortar antes da criação da primeira requisição. Os exemplos e avaliação são sintéticos, mas as instruções preservam o gate de termos/política. Não registrar textos integrais em logs. Experimentos já executados são imutáveis; alterações de dataset/prompt/configuração geram novo `experiment_id`.

## Plano de implementação

1. Definir modelos estritos para manifesto, execução append-only e avaliação humana; validar hashes e status do bundle B02.
2. Implementar montagem E1/E2 sobre porta/provider B06 e CLI `plan/run/resume`, com confirmações e limites explícitos para Gemini.
3. Implementar exportadores JSONL/CSV/Markdown, registros de falha sanitizados e retomada idempotente sem retry implícito.
4. Implementar anotação humana/schema, métricas e agregação com numeradores/denominadores e `N/A`.
5. Adicionar testes determinísticos fake para execução, saída, retomada, falhas/rate limit, segregação dev/evaluation, esquema, métricas e exports.
6. Documentar comandos de execução futura, atualizar `AGENTS.md` e docs afetadas, e atualizar B08 no backlog somente conforme evidência.

## Pendências explícitas

- Corpus aprovado ainda precisa ser congelado após confirmar hashes e revisão humana atualizada.
- A execução real depende de revisão de termos/política, disponibilidade do modelo Gemini escolhido, limites efetivos e autorização explícita de chamadas/tokens.
- As avaliações semânticas precisam ser preenchidas por revisores humanos após as execuções; nenhuma métrica real existe antes disso.
