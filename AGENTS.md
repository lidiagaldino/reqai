# ReqAI — Instruções para agentes de desenvolvimento

## Missão e escopo
Projeto de disciplina do IFSP, MVP demonstrável na semana de 7–13/12/2026 (meta interna 11/12). Priorize P0: autenticação, workspaces compartilhados, projetos, requisitos versionados, análise Gemini, refinamento manual, histórico e piloto acadêmico. P1 somente após P0 validado; P2 não implementar sem decisão explícita. Não presumir orçamento, modelo, data oficial ou responsável.

## Fonte de verdade
Leia `docs/PRD.md`, `docs/REQUIREMENTS.md` e `docs/BACKLOG.md` antes de planejar. Consulte o documento especializado para cada mudança; use a tabela abaixo. Em conflito, respeite a decisão explícita mais recente do usuário, registre a divergência e atualize specs afetadas antes do código. Não invente requisitos nem declare testes/resultados não executados. Preserve alterações existentes do usuário.

## Arquitetura e invariantes
- Monorepo `apps/web`, `apps/api`, `research`, `docs`; Next.js/TypeScript, FastAPI/Python, SQLAlchemy/Alembic, PostgreSQL, Supabase Auth.
- API em `apps/api/src/reqai/{api/v1,application,domain,infrastructure}`. Dependências apontam para domínio/aplicação; SDKs e ORM ficam na infraestrutura. Sem microsserviços, fila, RAG ou agentes de runtime no MVP.
- Workspace é tenant. Verifique JWT e membership atual no servidor em cada acesso, inclusive versões e análises. OWNER gerencia membros; MEMBER não. Proteja último OWNER. Recurso alheio retorna 404.
- Versões imutáveis com snapshot de contexto. Atualização concorrente obsoleta retorna 409. Análises vinculadas à versão e preservadas.
- Uma chamada de análise por execução, usando o SDK assíncrono `google-genai` isolado em infraestrutura, Structured Outputs JSON Schema/Pydantic e validação semântica determinística. Sem retry automático; idempotência, quota atômica e timeout. Não segure transação durante inferência.
- Saídas da IA são propostas, nunca regras aprovadas. Evidência literal, hipóteses identificadas, riscos potenciais. Não aprovar automaticamente. Fake explícito em CI/demo; nunca confundir com pesquisa real.
- Segredos exclusivamente server-side; não enviar dados pessoais desnecessários à IA, não logar textos integrais. Gemini Developer API no tier gratuito informa uso do conteúdo para melhoria dos produtos; usar apenas dados sintéticos/autorizados e rever termos atuais. Modo real somente com configuração e limite autorizados. Não executar chamadas reais, pagas, deploy, migrações em produção ou ações destrutivas sem autorização.
- Pesquisa B08 roda somente por `research.experiments.cli`; `plan` é sem rede, FakeProvider fica identificado e excluído de métricas de desempenho. Gemini exige corpus B02 congelado, flag de confirmação e limite de chamadas par aprovado. Persistir execuções append-only e saídas estruturadas validadas; logs apenas com IDs, estratégia, estado, latência, tokens conhecidos e erro sanitizado. Equivalência semântica é anotada por pessoas; não preencher métricas sem adjudicação, não tratar denominador zero como 0 e não usar saída do modelo como gabarito.

## Fluxo obrigatório por tarefa
1. Inspecione árvore, git status, código, contratos, testes e RF/T/B relacionados. Se repo vazio, não invente comandos existentes.
2. Escreva spec curta em `docs/specs/<id>-<slug>.md`: objetivo, RF, escopo/exclusões, aceite verificável, contrato/dados, segurança, testes, plano e pendências. Para tarefa apenas de planejamento, pare na spec. Em implementação solicitada, prossiga se decisões suficientes; pergunte somente sobre bloqueios materiais.
3. Implemente a menor fatia vertical que satisfaz o aceite, com testes. Não refatore fora do escopo. Atualize contratos/migrações/docs quando necessário.
4. Rode lint, typecheck, testes e build aplicáveis usando comandos reais do repo. Use fake no CI. Não esconda falhas nem enfraqueça asserts. Cobertura 80% é meta, não gate; testes críticos são gate.
5. Revise diff, isolamento de tenant, estados de erro e ausência de segredos. Entregue resumo, arquivos, RF/testes cobertos, comandos/resultados, limitações e próximos passos. Não faça commit/push sem pedido.

## Skills por contexto
| Skill | Quando usar | Fonte principal |
|---|---|---|
| reqai-spec-driven | Planejar, implementar ou revisar tarefa | PRD, REQUIREMENTS, BACKLOG |
| reqai-architecture | Camadas, bootstrap e ADR | ARCHITECTURE |
| reqai-backend | Casos de uso e FastAPI | REQUIREMENTS, API_CONTRACT |
| reqai-frontend | Next.js, integração e estados | DESIGN, API_CONTRACT |
| reqai-ui | Layout, componentes e acessibilidade | DESIGN |
| reqai-ai-engine | Prompts, schema, Gemini | AI_ENGINE_SPEC |
| reqai-database | SQLAlchemy e migrações | DATA_MODEL |
| reqai-security | JWT, tenant, privacidade e custos | SECURITY |
| reqai-api-contract | Alterar endpoints/DTOs | API_CONTRACT |
| reqai-testing | Testes, revisão e evidência | TEST_PLAN |
| reqai-research | Dataset, CLI e métricas | EXPERIMENT_PROTOCOL |
| reqai-observability | Logs, métricas e falhas | ARCHITECTURE, SECURITY |

Use somente skills relevantes, combinando segurança e testes em mudanças sensíveis. Caminhos de docs relativos à raiz. Codex: `.agents/skills/`; Claude Code: `.claude/skills/`.
