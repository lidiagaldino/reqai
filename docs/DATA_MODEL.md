# ReqAI — Modelo de dados

**Versão 2.0 | 04/12/2026 | Projeto de disciplina**

UUIDs, UTC, FKs e índices. PostgreSQL; migrações Alembic. Nenhum dado de pesquisa precisa de tabela própria.

```mermaid
erDiagram
 USERS ||--o{ MEMBERSHIPS : joins
 WORKSPACES ||--o{ MEMBERSHIPS : contains
 WORKSPACES ||--o{ PROJECTS : owns
 PROJECTS ||--o{ REQUIREMENTS : contains
 REQUIREMENTS ||--o{ VERSIONS : has
 VERSIONS ||--o{ ANALYSES : analyzed
```

| Tabela | Campos essenciais e restrições |
|---|---|
| users | id (subject JWT), email_normalized unique, created_at; sincronizar identidade verificada |
| workspaces | id UUID, name (1–150), created_by FK users.id, created_at |
| memberships | workspace_id FK, user_id FK, role OWNER/MEMBER, created_at; PK composta, CHECK do role, índice user_id e índice de paginação |
| projects | id UUID, workspace_id FK, name (1–150), context (até 20000), revision (inicia 1), created_by FK users.id, created_at, deleted_at nullable para exclusão lógica; índice de listagem `(workspace_id,created_at,id)` |
| requirements | id UUID, project_id FK, current_version_id FK versions.id (deferrable), revision (inicia 1), created_by FK users.id, created_at; índice `(project_id,created_at,id)` |
| versions | id UUID, requirement_id FK, number, title (1–150), story (1–10000), context_snapshot, content_hash SHA-256, created_by FK users.id, created_at; unique(requirement_id,number), índice de histórico; append-only |
| analyses | id, requirement_id, version_id FK, requested_by FK, idempotency_key, request_hash, status PROCESSANDO/CONCLUIDA/FALHA, result JSONB nullable, erro sanitizado, provider, model_id, prompt/schema version e hash, strategy, tokens_in/out nullable, latency_ms, started_at, finished_at; unique(requested_by,idempotency_key) |
| usage_daily | scope_id (`global` ou UUID do workspace), utc_date, reserved_calls; unique(scope_id,utc_date); reserva atômica para limite global e por workspace |

Resultado JSONB validado é suficiente nesta entrega; normalizar critérios/riscos e trilha de revisão se P1 for implementado (tabela review_decisions com analysis_id, item_id, actor_id, action, content, timestamp). A análise aponta para uma versão imutável e guarda somente o resultado validado, nunca resposta bruta. B05 registra requisito e versão inicial na mesma transação; atualização compara `revision` e `current_version_id`, bloqueia o requisito e insere nova versão quando título, história ou `context_snapshot` mudarem. O ponteiro atual é atualizado atomicamente. Toda versão referencia o contexto de negócio vigente como snapshot imutável; editar o projeto não modifica versões passadas. Membership é verificada por join antes de qualquer acesso ao workspace ou recursos descendentes. Listagens paginam por cursor estável `(created_at,id)` e requisitos são pesquisáveis em título/história com filtro de estado `DRAFT` (estado único do escopo atual). Projetos são excluídos logicamente por `deleted_at`; listagens e acessos do projeto/descendentes os ocultam e preservam os dados e versões para referências futuras. Mutações administrativas bloqueiam a linha do workspace antes de validar role e proteger o último OWNER. Sem acesso direto do browser ao banco; bloquear tabelas a anon/authenticated se expostas pelo Supabase. Migrações: identidade/workspace; projeto/história/versão; análise/quota. Testar upgrade vazio. Exclusão física e restauração de projetos e exclusão de requisitos/versões continuam fora do escopo.
