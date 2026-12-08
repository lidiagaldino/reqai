# B05 — Projetos, histórias e versões imutáveis

- Status: implementada; validação parcial
- Prioridade/dependência: P0; depende de B04 (workspace e membership).
- RF/T/S relacionados: RF-02, RF-03, RF-04, RF-12, RF-15; T02, T03, T04, T12, T15 e S01.
- Objetivo: permitir que membros de um workspace organizem projetos e histórias, mantendo autoria e snapshots imutáveis para histórico e análise futura.
- Dentro do escopo: criar/listar/consultar/editar/excluir logicamente projetos; editar nome e contexto de negócio; criar/listar/consultar/editar histórias; gerar versão inicial e nova versão em toda mudança efetiva de conteúdo; histórico paginado com autor/data/contexto; busca, filtro por estado e paginação; telas responsivas; isolamento por workspace; schema futuro compatível com `analyses.version_id`.
- Fora do escopo: exclusão física/restauração de projetos, exclusão de histórias/versões, análise de IA, chamadas Gemini, aprovação formal, comparação visual, respostas/revisão estruturada, exportação e estados de análise ainda não existentes.
- Decisões: membros OWNER e MEMBER podem ler/criar/editar projetos e histórias conforme RF-15; OWNER pode excluir logicamente projeto, pois remoção oculta o projeto e seus descendentes. A solicitação B05 de CRUD inclui `DELETE`; por divergência com a documentação-base, o contrato desta spec registra exclusão lógica via `deleted_at`, preservando histórias, versões imutáveis e futuras referências de análise. Projeto removido não aparece em listagens e seus recursos retornam 404; não há restauração nesta tarefa. Histórias P0 permanecem `DRAFT` com ou sem análise; o filtro de estado expõe esse estado definido pelo PRD sem antecipar fluxo de análise. Busca `q` cobre título e texto da história. Listas usam cursor opaco estável `(created_at,id)`, padrão 20/máximo 100. Cada versão guarda snapshot do contexto do projeto vigente no instante da criação; editar o contexto do projeto não reescreve versões anteriores. O snapshot também participa da comparação de mudança efetiva: ao editar uma história após mudança do contexto do projeto, é criada versão com o novo snapshot. `base_version_id` e `revision` protegem atualização concorrente com 409.

## Aceite

- Dado MEMBER ou OWNER com membership no workspace, quando criar/listar/consultar/editar projeto, então acessa somente projetos desse workspace e a edição concorrente obsoleta recebe 409.
- Dado projeto de workspace alheio, quando qualquer membro externo consultar ou alterar projeto, história ou versões, então recebe 404 sem dados do tenant.
- Dado projeto autorizado, quando criar uma história com título e texto válidos, então requisito, versão 1 e ponteiro atual são persistidos atomicamente com autor, data e snapshot do contexto vigente.
- Dado projeto ativo e OWNER do workspace, quando excluir o projeto, então ele é ocultado de listagens e consultas, não aceita mais alterações e mantém requisitos e versões no banco.
- Dado MEMBER no workspace, quando solicitar a exclusão do projeto, então recebe 403; usuário externo recebe 404.
- Dado requisito autorizado, quando editar título/texto com `base_version_id` e `revision` atuais, então conteúdo efetivamente alterado cria versão imutável e atualiza o ponteiro na mesma transação; envio sem mudança mantém a revisão atual.
- Dado update com versão/revisão obsoleta, quando concorrente já alterou requisito, então recebe 409 e nenhuma versão parcial é gravada.
- Dado membro autorizado, quando pesquisar, filtrar por `DRAFT` e paginar histórias, então itens e próximo cursor refletem filtros, ordenação estável e somente o tenant autorizado.
- Dado requisito com histórico, quando consultar versões, então recebe conteúdo completo, número, snapshot de contexto, autor e data, preservando versões antigas após edições e alteração posterior do contexto do projeto.
- Dado MEMBER sem papel administrativo, então operações de projetos e histórias continuam permitidas conforme RF-15; não se cria autorização granular nesta tarefa.
- Cada versão tem UUID estável e FK/índice apropriado para futuras análises vinculadas por `version_id`; nenhuma análise ou chamada ao Gemini é criada nesta tarefa.

## Contrato e dados

- `POST/GET /v1/workspaces/{workspace_id}/projects`: criar e listar projetos autorizados; listagem paginada.
- `GET/PATCH /v1/projects/{project_id}`: consultar e editar `{name,context,revision}`; retorno inclui `workspace_id`, autor/data e revisão.
- `DELETE /v1/projects/{project_id}`: somente OWNER; exclusão lógica responde 204 e oculta o projeto e seus recursos, preservando linhas e versões históricas; MEMBER recebe 403 e chamada posterior retorna 404.
- `POST/GET /v1/projects/{project_id}/requirements`: criar/listar requisitos; listagem aceita `q`, `state`, `limit`, `cursor`, retorna `{items,next_cursor}`.
- `GET /v1/requirements/{requirement_id}`: conteúdo da versão atual e metadados de revisão.
- `PUT /v1/requirements/{requirement_id}`: `{title,story,base_version_id,revision}`; retorna requisito e versão atualizada.
- `GET /v1/requirements/{requirement_id}/versions`: histórico paginado contendo ID/número, título, história, snapshot, hash, autor e data.
- Migration cria `projects`, `requirements`, `requirement_versions`; versões são append-only. `current_version_id` identifica a versão a ser referenciada por futura tabela de análises. Revisão do projeto/requisito começa em 1. Contexto e história obedecem limites publicados no contrato.
- Atualizar `API_CONTRACT.md`, `DATA_MODEL.md`, `TEST_PLAN.md` e README com rotas, filtros, cursor e migração executável.

## Segurança e privacidade

- Toda rota valida JWT e membership atual, usando joins do recurso até workspace; autorizações não confiam em `workspace_id` do body. Recurso externo responde 404.
- OWNER/MEMBER leem e criam/editam projetos e requisitos; apenas OWNER exclui logicamente o projeto; nenhuma chamada de IA ocorre. Textos não são gravados em logs.
- Revisões e versões usam transação, locks/compare-and-swap, FKs e unicidade `(requirement_id,number)`. Resposta 409 não substitui edição local no frontend.
- Snapshot de contexto fica restrito ao mesmo tenant e pode conter conteúdo de negócio; sem dados enviados externamente nesta tarefa.

## Plano

1. Registrar o `DELETE` lógico solicitado e consolidar contratos/testes de concorrência e tenant.
2. Criar domínio, portas, casos de uso, modelos e migration reversível para projetos, requisitos e versões.
3. Publicar DTOs/endpoints com autorização por workspace, cursor/filtros e erros documentados.
4. Implementar cliente web, navegação, listagem/detalhes de projetos, editor e histórico de requisito com estados de carregamento/vazio/erro/conflito.
5. Executar Pytest/Ruff, Vitest/lint/typecheck/build e migration/teste concorrente PostgreSQL quando o ambiente permitir; registrar pendências reais.

## Evidências

- Inspeção inicial: B04 entrega workspace/membership e seu provider/sidebar; não existem modelos, rotas, casos de uso ou telas de projetos, requisitos e versões.
- Implementação/testes: endpoints REST, exclusão lógica OWNER-only, migration Alembic `0003_projects_requirements`, telas e clientes web prontos. Pytest unitário API: 35 passaram; Ruff (`src tests migrations`): passou; Vitest: 36 passaram em 12 arquivos; ESLint, TypeScript e build Next.js passaram. `alembic upgrade head` passou em SQLite em memória para as três revisions.
- Limitações: o teste de concorrência real PostgreSQL (`tests/integration/test_requirement_version_concurrency.py`) não foi executado porque o daemon Docker/PostgreSQL de teste não está acessível. SQLite não comprova o comportamento de row locks. O workspace não contém diretório `.git`, portanto não foi possível conferir `git status`/diff.
