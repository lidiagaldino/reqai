# ReqAI — Arquitetura

**Versão 2.0 | 04/12/2026 | Projeto de disciplina**

## Decisões (ADRs)
- ADR-01: FastAPI + Next.js, monólito modular; PostgreSQL via SQLAlchemy/Alembic; Supabase Auth proposto.
- ADR-02: Gemini Developer API via adaptador `google-genai` assíncrono e fake determinístico; nenhum modelo local. Decisão OpenAI anterior substituída pela solicitação explícita de migração Gemini.
- ADR-03: endpoint de análise síncrono com I/O assíncrono e timeout; sem fila/worker nesta entrega.
- ADR-04: workspace como tenant, membership OWNER/MEMBER; nenhuma autorização confiada à UI.
- ADR-05: piloto via CLI, sem laboratório gráfico; execução local Docker Compose ou PostgreSQL Supabase.
- ADR-06: deploy público opcional; HTTPS obrigatório se publicado. Não criar infraestrutura complexa.

```mermaid
flowchart LR
 U[Equipe] --> W[Next.js]
 W --> A[FastAPI]
 W --> S[Supabase Auth]
 A --> D[(PostgreSQL)]
 A --> L[LLMProvider]
 L --> G[Adaptador google-genai]
 G --> O[Gemini Developer API]
 R[CLI pesquisa] --> L
 R --> F[Resultados locais]
```

## Organização
`apps/api/src/reqai/{api/v1,application,domain,infrastructure}`; `apps/web/{app,features,components,lib}`; `research/{datasets,annotations,experiments,results}`; `docs/`. Domínio não depende do SDK. Módulos identity, workspaces, projects, requirements, analysis e llm. Casos de uso autorizam recurso, repositórios aplicam filtros de tenant. Pydantic valida contrato; API gera OpenAPI.

## Fluxo de análise
1. Validar token, membership, versão atual, limites e chave idempotente.
2. Persistir referência ao snapshot já versionado e execução PROCESSANDO; no modo Gemini, reservar quota atomicamente nos escopos global e workspace. Fake local não consome quota externa. Commit antes da chamada.
3. Chamar Gemini com deadline (60 s), cliente assíncrono, uma requisição, retries e continuação automáticos desativados; validar saída.
4. Persistir resultado JSONB ou erro sanitizado em transação, condicionado ao estado PROCESSANDO; revalidar membership para retornar conteúdo. Se deadline expirado, marcar FALHA em consulta ou rotina de limpeza; resposta tardia não sobrescreve estado terminal.
5. Frontend exibe loading; se conexão cair, consulta GET por ID recuperado via listagem ou repete a mesma chave; não repete chamada automaticamente. Ação explícita posterior usa nova chave. Chamada já enviada pode ser cobrada mesmo com timeout.

## Configuração e operação
Variáveis server-side: DATABASE_URL, SUPABASE_JWT_ISSUER, SUPABASE_JWKS_URL, SUPABASE_JWT_AUDIENCE, configuração de algoritmos/chave JWT, `GEMINI_API_KEY`, `GEMINI_MODEL`, `LLM_MODE=fake|gemini`, `MAX_CALLS_PER_DAY`, `MAX_OUTPUT_TOKENS` e `ANALYSIS_TIMEOUT_SECONDS`. O modo fake é padrão; real exige chave/modelo/limites aprovados. Frontend só recebe URL/chave pública de Auth e base API. CORS restrito. Health/readiness sem segredos. Logar request_id, analysis_id, status, latência e tokens disponíveis, sem texto integral. CI com lint/testes/fake; migração e seed sintético. Ver [SECURITY.md](SECURITY.md).
