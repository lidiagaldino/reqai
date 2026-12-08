# B11 — Qualidade, correções e demo
- Status: validação parcial; gates automatizados concluídos, validação de navegador e Supabase real pendentes
- RF/T/S relacionados: RF-01–10, RF-12, RF-15, RF-16, RF-19, RF-20, RF-22, RF-23; T01–T10, T12, T15, T16, T19, T20, S01–S06, A01–A02.
- Objetivo e contexto: auditar a entrega B01–B09 contra as especificações, corrigir defeitos confirmados, executar os gates aplicáveis e preparar uma demo local reproduzível com dados sintéticos do CNPJ Alfanumérico.
- Dentro do escopo: auditoria backend/frontend/pesquisa; testes unitários, integração PostgreSQL e jornada E2E/smoke disponível; autorização e isolamento; versões, histórico, refinamento e reanálise; provider fake e falhas Gemini mockadas; contratos REST/TypeScript; responsividade, acessibilidade e estados da UI; segredos, configuração e `.gitignore`; cobertura existente; seed aditivo idempotente e documentação de demo/README.
- Fora do escopo: inferência real Gemini, dados pessoais/reais, alteração do corpus ou resultados B02/B10, deploy, migração destrutiva, decisão de produto P1/P2 e ampliação do escopo além dos defeitos encontrados.
- Dependências e decisões pendentes: não há runner de navegador configurado nem projeto/credenciais Supabase de teste neste ambiente. A lista do pedido termina em “Criação”; considera-se incluído um seed reproduzível e roteiro de demo, coerentes com B11 e o TEST_PLAN.

## Aceite
- Dado o código e documentação B01–B09, quando auditados contra PRD, requisitos, backlog, contratos e TEST_PLAN, então pendências e inconsistências ficam registradas com evidência, severidade e ação/limitação.
- Dado os fluxos críticos, quando executadas as suítes, então os comandos, contagens e falhas reais são registrados; testes que dependem de PostgreSQL não são substituídos por SQLite nem declarados verdes sem execução.
- Dado dois membros do mesmo workspace e uma conta externa, quando se exercita a jornada de requisito, análise fake, refinamento, nova versão, reanálise e histórico, então o conteúdo compartilhado funciona e a conta externa recebe 404 nos recursos protegidos.
- Dado os cenários de análise, quando o provider é falso ou mockado, então timeout, rate limit, falha, resposta incompleta/inválida, evidência inválida, idempotência e ausência de retry/fallback externo são cobertos sem chamada Gemini real.
- Dado o frontend e contratos, quando revisados/testados, então estados de carregamento, vazio, falha, conflito, resultado e acesso são acessíveis em teclado e utilizáveis em viewport móvel; nenhuma credencial server-side aparece no bundle.
- Dado uma conta já autenticada no ReqAI local, quando o seed sintético é executado duas vezes, então o workspace/projeto/histórias de demo permanecem únicos, ficam vinculados ao usuário informado e nenhuma análise real é disparada.

## Contrato e dados
- Sem mudança de contrato REST ou schema público salvo defeito comprovado.
- Dados da demo: workspace/projeto “CNPJ Alfanumérico”, organização e histórias fictícias; incluir formato misto como requisito de sistema sem usar CNPJ de pessoa/empresa real. O seed deve usar APIs/repos existentes ou transação de banco coerente com invariantes, ser idempotente e não remover dados.
- Atualizar README e referências B11 no backlog somente com fatos e validações observados.

## Segurança e privacidade
- `LLM_MODE=fake` por padrão de demo; nenhuma chamada real/paga; sem dados pessoais ou identificadores reais.
- Seed limitado a ambiente local de desenvolvimento e usuário interno existente; não inserir credenciais, inventar JWT nem conceder acesso a usuário arbitrário.
- Revisar configuração/env, `.gitignore`, rotas tenant, mensagens, logs, bundle e artefatos. Preservar dados de pesquisa congelados e alterações existentes.

## Plano
1. Mapear documentação, código, testes existentes e divergências B01–B09; criar matriz de evidências.
2. Executar testes e gates existentes; inspecionar e corrigir defeitos confirmados com testes de regressão.
3. Acrescentar seed sintético local idempotente e orientar a demo no README.
4. Executar novamente as verificações aplicáveis, revisar autorização, acessibilidade, env/segredos e diff; atualizar backlog/spec com resultados e bloqueios.

## Auditoria B01–B09

| Área | Evidência e resultado |
|---|---|
| B01 / configuração | Compose e `.env.example` usavam `LLM_MODE=gemini` por padrão, em conflito com fake como padrão seguro. Ambos agora usam `fake`; Compose valida. Nenhuma chave necessária para testes. |
| B02 / pesquisa | `dataset_validation.py` confirma dev=2, avaliação=6 e distribuição 2/2/2. Os 43 testes e Ruff passam; dados congelados e artefatos B10 não foram alterados. |
| B03 / identidade | JWT, assinatura, issuer, audience, expiração e sessão cobertos por testes. Login real Supabase permanece pendente por não haver ambiente de autenticação de teste. |
| B04 / workspace | OWNER/MEMBER, último OWNER, recursos cross-tenant e revogação testados em SQLite e PostgreSQL. Os fixtures PostgreSQL inseriam membership sem confirmar workspace; a ordem de flush foi corrigida. |
| B05 / projetos e versões | Snapshots e conflitos são testados por API; corrida concorrente de edição agora passa em PostgreSQL. |
| B06–B07 / análise | Fake estruturado e Gemini mockado cobrem timeout, rate limit, incomplete, schema/evidência inválidos, rejeições, tokens ausentes, idempotência e falhas sanitizadas. Quota concorrente no PostgreSQL também está coberta. Não houve inferência real. |
| B08 / experimento | Dataset e 43 testes passam; Ruff com a configuração de CI apontou linhas acima de 100 caracteres, corrigidas sem alterar lógica nem dados. |
| B09 / refinamento e histórico | Teste API E2E cobre duas pessoas compartilhando, análise fake, edição versionada, reanálise, histórico e remoção; Vitest cobre respostas, erro 409 com rascunho preservado e histórico. |
| Documentação/UI | README descrevia B01–B07 e tratava refinamento/histórico como futuro; atualizado para B01–B09 e demo CNPJ. Mensagem genérica da tela de história deixou de rotular todo erro como falha ao salvar. |
| Observabilidade | `X-Request-ID` aceito do cliente não tinha limite nem validação de caracteres. Agora valores inválidos/longos são substituídos por UUID; testes cobrem cabeçalho e envelope de erro. |

## Cobertura e limitações

- RF-01, RF-22 e RF-23: `test_auth.py`, `test_workspaces_api.py`, `test_identity_api.py`, `test_workspace_owner_lock.py` e jornada E2E.
- RF-02–04, RF-12 e RF-15: `test_projects_requirements_api.py`, `test_requirement_version_concurrency.py`, `test_analysis_api.py`, jornada E2E e componentes React de projeto/histórico/refinamento.
- RF-05–10 e RF-16: `test_gemini_provider.py`, `test_analysis_schema.py`, `test_analysis_api.py`, `test_analysis_quota.py`, `test_analysis_quota_postgres.py` e testes do painel de análise.
- RF-19–20: `research/tests` e validador B02.
- A API tem uma jornada E2E na fronteira HTTP (FastAPI TestClient), não no navegador. O frontend tem testes Vitest/jsdom; não há Playwright/Cypress instalado. Login interativo Supabase e verificação visual em viewport real não foram executados.
- Não há `coverage.py`/`pytest-cov` nem provider de coverage no Vitest; portanto não há percentual medido. A cobertura foi analisada por RF/T e testes existentes. A meta de 80% segue como objetivo, não gate.
- O seed e as guardas foram testados em SQLite e PostgreSQL descartável, inclusive execução repetida. Não foi aplicado ao banco Compose ativo nem a uma conta Supabase real.

## Evidências
- API: `TEST_DATABASE_URL=... uv run pytest -q` — 83 passaram em PostgreSQL descartável; uma advertência Starlette sobre `httpx` no TestClient.
- API lint: `uv run ruff check src tests migrations` — passou.
- Pesquisa: `python -m pytest research/tests -q` — 43 passaram; `research/dataset_validation.py` — válido; Ruff com `apps/api/pyproject.toml` — passou.
- Web: Vitest — 57 passaram em 15 arquivos; ESLint, `tsc --noEmit` após build e `next build --webpack` — passaram.
- Banco: `alembic upgrade head` executado duas vezes no PostgreSQL descartável; Compose config validado.
- Segurança: `.env`, `apps/api/.env` e `apps/web/.env` estão ignorados; o `.env` web contém somente chaves `NEXT_PUBLIC_*`. Busca por padrões de chaves privadas/API não encontrou correspondências no código nem no bundle web.
- Nenhuma chamada Gemini real/paga, deploy, migração de produção ou alteração de dados do piloto foi feita.
- Pendentes: E2E de navegador, login Supabase real e demonstração visual manual/responsiva no ambiente da usuária. O item final truncado “Criação” foi interpretado como seed/roteiro de demo; pode ser ajustado se era outro artefato.
