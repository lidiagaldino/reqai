# B07 — Análise de requisitos e apresentação dos resultados

- Status: implementada; validação PostgreSQL concorrente pendente
- RF/T/S relacionados: RF-05–10, RF-15–16; RN-02, RN-03–14; T05–T10, T15–T16, S01–S06, A01–A02.
- Objetivo e contexto: permitir iniciar uma análise da versão escolhida de uma história com o `LLMProvider` Gemini já implementado na B06, persistir a execução e apresentar o resultado validado no detalhe do requisito.
- Dentro do escopo: schema Pydantic estrito de análise; prompt versionado; validação semântica determinística; execução síncrona com estado persistido antes da inferência; idempotência, quota e telemetria; listagem/consulta de execuções autorizadas; painel responsivo com resumo, cinco dimensões, achados/evidências/severidade/sugestão, BDD/origem, riscos/mitigação, perguntas, modelo, versão, data e latência; estados sem análise, carregamento, falha, timeout e rate limit; fake estruturado identificado para CI/desenvolvimento.
- Fora do escopo: respostas/dispensas de perguntas, edição/refinamento a partir da análise, reanálise automática, aprovação formal, revisão estruturada, exportação, comparação visual, pesquisa experimental e qualquer chamada Gemini real durante desenvolvimento/testes.
- Dependências e decisões pendentes: depende de B05 (versões) e B06 (`google-genai` async). A inspeção encontrou o SDK, a porta `LLMProvider` e o fake bootstrap, mas não há ainda contrato de saída, caso de uso, persistência ou rotas de análise. B07 adiciona essa fatia backend mínima prevista nos contratos/arquitetura; não altera o SDK Gemini nem seus erros.

## Aceite

- Dado MEMBER ou OWNER autorizado e uma versão acessível, quando solicitar análise com `Idempotency-Key`, então é criada uma execução ligada àquele `version_id`, com status inicial PROCESSANDO persistido antes da chamada, sem transação aberta durante inferência.
- Dado retorno válido do provider, quando concluir a execução, então a resposta CONCLUIDA persiste somente resultado Pydantic validado e metadados disponíveis; uma saída fake é marcada explicitamente como fake.
- Dado timeout, limite do provider, indisponibilidade, recusa ou resposta/schema/evidência inválidos, quando a chamada terminar, então a execução persiste como FALHA com código e mensagem sanitizados; a quota global/workspace retorna 429 antes de uma chamada Gemini. Execuções do provider fake não consomem quota externa.
- Dado o mesmo usuário, chave de idempotência e payload, quando repetir POST, então a API devolve a execução existente (200 terminal ou 202 em processamento) sem consumir quota nem chamar o provider outra vez; a mesma chave com versão/payload diferente recebe 409.
- Dado análise de uma versão, quando outro membro do workspace autorizado consultar sua lista ou detalhe, então vê o mesmo snapshot e metadados; pessoa sem membership atual recebe 404, inclusive se membership for removida durante uma chamada.
- Dado uma análise concluída, então a tela apresenta summary, cinco dimensões (1–5 ou N/A, sem score agregado), problemas com severidade/evidência/sugestão, cenários Dado/Quando/Então com origem explícita/inferida/sugerida, riscos com mitigação, perguntas, modelo, versão, data e duração.
- Dado ausência de análise, carregamento, falha, timeout ou rate limit, então a tela mostra estado textual acessível, permite somente recuperação/retry explícito adequado e nunca renderiza dados de demonstração fixos.
- Nenhuma análise muda a história/status, responde perguntas, aprova critérios ou inicia refinamento da B09.

## Contrato e dados

- `POST /v1/requirements/{requirement_id}/analyses`, Bearer JWT, header `Idempotency-Key` e JSON `{version_id}`. Nova execução retorna 201 terminal; chave existente retorna 200 terminal ou 202 PROCESSANDO; mesma chave com outro hash retorna 409; limite global/workspace do provider Gemini retorna 429. Falha do provider é recurso criado com status FALHA/201, conforme contrato existente. O provider fake não reserva quota, pois não realiza chamadas externas.
- `GET /v1/requirements/{requirement_id}/analyses?version_id=&limit=&cursor=` retorna `{items,next_cursor}`; `GET /v1/analyses/{analysis_id}` retorna execução autorizada. Paginação segue cursor `(created_at,id)`, padrão 20/máximo 100.
- Response inclui `id`, `requirement_id`, `version_id`, `status`, `result|null`, `error: {code,message}|null` sanitizado, `provider`, `model_id`, `prompt_version`, `schema_version`, `strategy`, `tokens_in/out|null`, `latency_ms`, `started_at`, `finished_at|null` e `is_fake`.
- Result estrito: `summary`, `limitations[]`, `quality[]`, `issues[]`, `criteria[]`, `risks[]`, `questions[]`, conforme `AI_ENGINE_SPEC.md`. Evidências só aceitam `title`, `story` ou `context`, e `quote` precisa ser substring literal da versão; validar dimensões, enums, IDs e referências antes de persistir.
- Criar `analyses` e `usage_daily` via migration. Execução referencia uma versão imutável; idempotência única por `(requested_by,idempotency_key)` com hash do payload; quota atômica diária por scope global e workspace somente para provider externo Gemini. Registrar versão/hash do prompt/schema, modelo observado, tokens disponíveis e latência; ausência de usage permanece `null`.
- Atualizar `API_CONTRACT.md`, `DATA_MODEL.md`, `ARCHITECTURE.md`, `TEST_PLAN.md` e README com fluxo de análise, schema, falhas, idempotência, quota e configuração.

## Segurança e privacidade

- Autenticar JWT e verificar membership atual por join da análise até versão/requisito/projeto/workspace em criação, listagem e detalhe; ocultar recurso externo com 404. Revalidar membership após inferência e antes de retornar conteúdo.
- Construir snapshot do servidor a partir da versão pedida; ignorar texto/contexto do body. Enviar somente título, história e contexto, sem user ID/e-mail/token. Texto da história e contexto são dados não confiáveis, separados da instrução de sistema.
- Persistir PROCESSANDO em transação curta; reservar atomicamente quota somente para Gemini real e fazer commit antes do provider. Persistir apenas output estruturado validado ou erro sanitizado, sem prompt, resposta bruta ou exceção do SDK nos logs.
- Reusar `GEMINI_MODEL`, timeout, limite de tokens e `LLMProvider` B06. Nenhuma chamada real é feita nos testes; o fake é explicitamente identificado e nunca é usado como resposta de produção quando `LLM_MODE=gemini`.

## Plano

1. Criar spec, contrato Pydantic, prompt versionado e testes de validação/idempotência/tenant antes da integração.
2. Implementar entidades/repositories/use cases e migration de análises/quota, sem segurar transação na chamada async.
3. Expor endpoints documentados e conectar provider real configurado ou fake estruturado, sem executar inferência real.
4. Adicionar painel de análise ao detalhe da versão, estados e renderização escapada/acessível de todos os blocos.
5. Rodar Pytest/Ruff, Vitest/lint/typecheck/build e migration SQLite; executar PostgreSQL concorrente se ambiente estiver acessível; atualizar backlog com evidências e pendências.

## Evidências

- Inspeção inicial: B06 implementa `LLMProvider`, `GeminiProvider`, factory/configuração e testes mockados; o bootstrap tem apenas stub fake. Não existe schema de resultado, prompt operacional, tabela/route/use case de análise nem cliente/painel web.
- Implementação: fluxo Gemini/fake ligado a `version_id`, migration de análise/quota, endpoints autorizados, tela responsiva e estados de análise entregues. A camada `GeminiProvider` B06 permaneceu sem alterações; nenhum conteúdo de história é enviado pela UI fora de uma execução explícita.
- Testes: `apps/api/.venv/bin/ruff check src tests/unit/test_analysis_schema.py tests/integration/test_analysis_api.py migrations` passou; `apps/api/.venv/bin/pytest -q tests/unit tests/integration/test_analysis_api.py` — 45 passaram; `DATABASE_URL=sqlite+pysqlite:////private/tmp/reqai-b07-migration-final.sqlite apps/api/.venv/bin/alembic upgrade head` passou do zero em SQLite; `npm run test` — 41 passaram em 13 arquivos; `npm run lint`, `npm run typecheck` e `npm run build` passaram.
- Limitações: integração Gemini real não foi executada por falta de autorização. A suíte concorrente PostgreSQL não foi executada porque `TEST_DATABASE_URL` não está configurado; SQLite não comprova o comportamento concorrente dos UPSERTs do PostgreSQL. O checkout não contém `.git`, então `git status`/diff não está disponível neste ambiente.
