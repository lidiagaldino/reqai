# B04 — Workspaces e membership

- Status: implementada; validação parcial
- RF/T/S relacionados: RF-22, RF-23, T22, T23 e S01.
- Objetivo e contexto: materializar o workspace como tenant e permitir que usuários autenticados criem, selecionem e administrem espaços compartilhados com membership OWNER/MEMBER.
- Dentro do escopo: entidades e migration SQLAlchemy/Alembic, endpoints REST, transações, autorização por membership atual, criação/edição/listagem/seleção no frontend, inclusão e remoção de membros já registrados, testes de papéis e isolamento.
- Fora do escopo: convites e e-mails, cadastro de usuário a partir de membership, promoção/rebaixamento de papel, exclusão de workspace, permissões granulares, projetos e requisitos.
- Dependências e decisões: B01 fornece PostgreSQL/Alembic e identidade sincronizada por `GET /v1/me`; B03 fornece Supabase Auth, token Bearer e layout protegido. Editar nome é ação exclusiva de OWNER. Membership criado por e-mail sempre recebe MEMBER. O último OWNER não pode ser removido.

## Aceite
- Dado JWT válido, quando um usuário criar workspace com nome não vazio de até 150 caracteres, então workspace e membership OWNER são persistidos na mesma transação.
- Dado usuário autenticado, quando listar workspaces, então recebe somente espaços em que possui membership, junto do próprio papel.
- Dado OWNER, quando editar o nome ou listar/incluir/remover membros, então a operação é permitida e atualiza estado persistido.
- Dado MEMBER, quando tentar editar workspace ou administrar membros, então recebe 403; ainda pode listar workspace e membros.
- Dado usuário sem membership, quando acessar, editar ou listar membros de workspace alheio, então recebe 404 sem revelar sua existência.
- Dado OWNER que adiciona membro, quando o e-mail normalizado corresponder a usuário já registrado, então cria membership MEMBER; usuário não registrado falha com resposta genérica e membership duplicado retorna 409.
- Dado o único OWNER, quando tentarem removê-lo, então a API retorna 409 e preserva o OWNER; membro inexistente no workspace retorna 404.
- Dado remoções concorrentes de OWNER, quando mais de uma transação tentar deixar o workspace sem proprietário, então o bloqueio transacional permite no máximo remoções que preservem um OWNER.
- Dado usuário autenticado na UI, quando selecionar um workspace listado, então a seleção persiste por usuário e abre a página do workspace; a sidebar permite trocar entre memberships autorizadas.
- Dado OWNER na tela de membros, quando incluir ou remover membro, então recebe confirmação de sucesso/erro; controles de administração não aparecem para MEMBER.

## Contrato e dados
- `POST /v1/workspaces` recebe `{name}` e responde 201 com `{id,name,role,created_at}`; ator recebe `role=OWNER`.
- `GET /v1/workspaces?limit=20&cursor=...` responde `{items:[{id,name,role,created_at}],next_cursor}` apenas para memberships do ator; limite máximo 100.
- `PATCH /v1/workspaces/{workspace_id}` recebe `{name}`; OWNER recebe 200 com workspace, MEMBER 403, outsider 404.
- `GET /v1/workspaces/{workspace_id}/members?limit=20&cursor=...` responde `{items:[{user_id,email,role,created_at}],next_cursor}` para membros; limite máximo 100.
- `POST /v1/workspaces/{workspace_id}/members` recebe `{email}` e responde 201 com membership MEMBER. E-mail inexistente gera 404 genérico, duplicidade 409.
- `DELETE /v1/workspaces/{workspace_id}/members/{user_id}` responde 204; protege último OWNER com 409.
- Criar `workspaces(id UUID, name, created_by, created_at)` e `memberships(workspace_id,user_id,role,created_at)`. Membership tem PK composta, FK para users/workspaces e CHECK para OWNER/MEMBER; índice por user_id. Migration é reversível.
- Repositório consulta sempre pelo par workspace/usuário para autorização. Mutações administrativas bloqueiam a linha do workspace antes de conferir role e contagem de OWNER.

## Segurança e privacidade
- Todas as rotas usam `get_verified_identity`; identidade vem do JWT verificado, nunca do body.
- Não existe busca global/listagem de e-mails. Inclusão faz lookup exato casefold do usuário já sincronizado, com mensagem genérica se indisponível.
- Membership do workspace é checada em toda operação. Primeiro ocultar workspace alheio com 404; depois distinguir papel insuficiente com 403.
- Apenas OWNER pode alterar nome ou membership. Todo novo membro tem papel MEMBER. O último OWNER não é removível.
- Seleção local guarda somente UUID como preferência, separada por usuário; cada troca é validada contra a lista retornada pela API.

## Plano
1. Testar DTOs, casos de uso, transações e API para owner/member/outsider, duplicidade, e-mail indisponível, último owner e isolamento.
2. Adicionar domínio, portas, casos de uso, modelos e migration Alembic.
3. Publicar endpoints `/v1/workspaces` e `/v1/workspaces/{id}/members` com contrato e erros documentados.
4. Substituir seletor desabilitado da B03 por seletor conectado, listagem/criação, edição e tela de membros; preservar loading/erro/vazio e acessibilidade.
5. Rodar pytest/Ruff, Vitest/lint/typecheck/build e teste de migration em banco isolado; registrar bloqueios de ambiente.

## Evidências
- Inspeção: não existiam modelos, rotas, casos de uso ou migration de workspaces; API contract listava criação/listagem/members e não incluía PATCH de edição.
- Implementação: domínio e casos de uso separados, repositório SQLAlchemy, migration reversível `0002_create_workspaces`, rotas REST paginadas, seletor autenticado na sidebar, listagem/criação/edição e gerenciamento de membros. O contrato e o modelo de dados foram atualizados para refletir membership, papéis e operações.
- Testes: API `pytest tests/unit -q` (30 passaram); web `npm test -- --reporter=dot` (9 arquivos, 26 passaram); `npm run lint`, `npm run typecheck`, `npm run build`, `ruff check` e `alembic upgrade head` em SQLite em memória passaram.
- Teste PostgreSQL concorrente: não executado. O daemon Docker está inacessível neste ambiente (`permission denied` ao conectar a `~/.docker/run/docker.sock`); a suíte `tests/integration/test_workspace_owner_lock.py` requer um banco descartável definido em `TEST_DATABASE_URL`.
- Não foram feitas chamadas a Supabase ou a provedores de IA. A autenticação da API foi exercitada com JWTs de teste; a interface usa os fluxos de sessão existentes da B03.
- Limitações/pendências: repetir o teste de concorrência e a migration em PostgreSQL quando o daemon/banco de teste estiver disponível; autenticação real no Supabase não foi objeto desta tarefa. Não há diretório `.git` neste workspace para produzir uma revisão baseada em diff.
