# ReqAI — Contrato REST

**Versão 2.0 | 04/12/2026 | Projeto de disciplina**

Base `/v1`; JSON UTF-8, Bearer JWT, UUID, UTC. Campos extras rejeitados. Rotas privadas consultam membership em cada acesso. 401 identidade inválida; 404 recurso fora do tenant; 403 membro sem papel administrativo; 409 conflito; 422 validação; 429 limite; 503 indisponibilidade. Login/logout via Supabase Auth.

| Método e rota | Entrada | Resposta |
|---|---|---|
| GET /me | — | 200 `{id,email,created_at}` após validar JWT e sincronizar identidade |
| POST /workspaces | `{name}` | 201 `{id,name,role=OWNER,created_at}`; workspace e OWNER atômicos |
| GET /workspaces | `limit` (20; máx. 100), `cursor` | 200 `{items:[{id,name,role,created_at}],next_cursor}`; apenas memberships atuais |
| PATCH /workspaces/{w} | `{name}` | 200 workspace; somente OWNER |
| GET /workspaces/{w}/members | `limit` (20; máx. 100), `cursor` | 200 `{items:[{user_id,email,role,created_at}],next_cursor}`; OWNER e MEMBER |
| POST /workspaces/{w}/members | `{email}` | 201 membership MEMBER de usuário registrado |
| DELETE /workspaces/{w}/members/{u} | — | 204; último OWNER protegido |
| POST /workspaces/{w}/projects | `{name,context}` | 201 projeto com revisão 1 |
| GET /workspaces/{w}/projects | `limit`, `cursor` | 200 `{items,next_cursor}`; projetos do workspace |
| GET /projects/{p} | — | 200 projeto autorizado |
| PATCH /projects/{p} | `{name,context,revision}` | 200 projeto; revisão obsoleta 409 |
| DELETE /projects/{p} | — | somente OWNER; 204 exclusão lógica; projeto e descendentes retornam 404 e ficam fora das listagens; histórico preservado; repetição retorna 404 |
| POST /projects/{p}/requirements | `{title,story}` | 201 requisito e versão 1 atômicos |
| GET /projects/{p}/requirements | `q`, `state`, `limit`, `cursor` | 200 `{items,next_cursor}`; busca título/história; estado P0 `DRAFT` |
| GET /requirements/{r} | — | 200 requisito e versão atual |
| PUT /requirements/{r} | `{title,story,base_version_id,revision}` | 200 versão atual/nova; conteúdo igual mantém versão |
| GET /requirements/{r}/versions | `limit`, `cursor` | 200 `{items,next_cursor}`; conteúdo, snapshot, autor e data |
| GET /requirements/{r}/analyses | `version_id` opcional, `limit` (20; máx. 100), `cursor` | 200 `{items,next_cursor}`; mais recentes primeiro, cursor continua para análises anteriores; filtro por versão opcional |
| POST /requirements/{r}/analyses | `{version_id}`; header `Idempotency-Key` | 201 execução recém-criada; 200 repetição terminal; 202 repetição em processamento; 409 chave reutilizada com outra versão; 429 quota Gemini global/workspace |
| GET /analyses/{a} | — | 200 execução |

Membro adicionado deve ter autenticado uma vez para registro interno. Não permitir busca global de e-mails; apenas OWNER pode adicionar por endereço exato e sempre com role MEMBER; endereço indisponível recebe mensagem genérica. Membership duplicado retorna 409. OWNER não remove o último OWNER (409). Workspace fora do tenant retorna 404; MEMBER sem papel administrativo retorna 403. Listagens limitadas (default 20, máximo 100, cursor opaco estável por created_at/id). Nome de workspace/título até 150 caracteres, história até 10000, contexto até 20000; limite de tokens adicional. Busca `q` é case-insensitive sobre título/história; `state` aceita `DRAFT` no escopo atual; estado não altera autorização. Revisões de projeto/requisito começam em 1. `PUT` com base obsoleta retorna 409 e não cria versão; conteúdo efetivamente igual não gera nova versão. Cada versão grava snapshot do contexto de negócio vigente, autor, data e hash; versões anteriores são somente leitura. `current_version_id` identifica a versão que uma futura análise referenciará. `DELETE` de projeto exige OWNER, marca `deleted_at`, responde 204 e preserva projetos, requisitos e versões no banco; o projeto e os recursos descendentes deixam de ser listados e retornam 404. Não há restauração nesta tarefa. Repetir falha de análise usa nova chave explícita; mesma chave com outro payload retorna 409. POST registra execução FALHA mesmo se provedor falhar; status HTTP 201 indica recurso criado, não análise bem-sucedida.

Workspace e membros usam o mesmo envelope de erro `{error:{code,message,request_id}}`. `PATCH` de MEMBER retorna 403; workspace não associado ao ator sempre retorna 404. A seleção no frontend é uma preferência local por usuário e não concede autorização.

```json
{"id":"analysis-uuid","requirement_id":"requirement-uuid","version_id":"version-uuid","status":"CONCLUIDA","result":{"summary":"Exemplo parcial"},"error":null,"provider":"gemini","model_id":"configured-model","prompt_version":"v2","schema_version":"v1","strategy":"ZERO_SHOT","tokens_in":null,"tokens_out":null,"latency_ms":1250,"started_at":"2026-12-06T12:00:00Z","finished_at":"2026-12-06T12:00:01Z","is_fake":false}
```
Exemplo esquemático; resultado completo em [AI_ENGINE_SPEC.md](AI_ENGINE_SPEC.md). FALHA: result null, error com code/message sanitizados. Erro HTTP: `{"error":{"code":"VERSION_CONFLICT","message":"Atualize a página.","request_id":"..."}}`. A API grava PROCESSANDO antes da chamada e não mantém transação aberta durante inferência. Somente o provider Gemini reserva quota diária global/workspace; o fake determinístico não chama serviço externo e não consome essa quota. Timeout, rate limit, indisponibilidade, recusa ou saída inválida ficam persistidos como FALHA e retornam 201 por serem execuções recém-criadas. A falha do Gemini pode usar `LLM_INVALID_REQUEST` (400/`INVALID_ARGUMENT`), `LLM_AUTHENTICATION_FAILED` (401/`UNAUTHENTICATED`), `LLM_ACCESS_DENIED` (403/`PERMISSION_DENIED`), `LLM_MODEL_UNAVAILABLE` (404/`NOT_FOUND`) ou `LLM_REQUEST_REJECTED` para outros 4xx; `LLM_OUTPUT_INCOMPLETE`, `LLM_OUTPUT_SCHEMA_INVALID` e `LLM_OUTPUT_EVIDENCE_INVALID` distinguem saída interrompida, contrato estrutural inválido e evidência sem correspondência literal. `LLM_RATE_LIMITED`, `LLM_TIMEOUT`, `LLM_UNAVAILABLE` e `LLM_INVALID_RESPONSE` cobrem as demais categorias do provider. Mensagens são sanitizadas, sem corpo ou texto bruto do SDK. Quota ReqAI excedida retorna 429 antes da chamada. Replay da mesma chave/payload não chama o provider novamente; em desconexão, consultar a lista ou repetir a mesma chave. `is_fake=true` identifica uma resposta determinística sem IA. O refinamento manual B09 usa `PUT /requirements/{r}`: respostas revisadas pela pessoa são incorporadas ao texto/contexto e persistidas somente no novo snapshot imutável. Respostas individuais fora do snapshot, descarte de perguntas, workflow de revisão e aprovação continuam fora do contrato. O GET de análises sem `version_id` consulta o histórico do requisito; o filtro recupera as execuções de uma versão. Funcionalidades P1 futuras (decisões por item, respostas/dispensas individuais auditadas e exportação) exigem aditivo de contrato. Aprovação formal e exclusão self-service fora do P0.
