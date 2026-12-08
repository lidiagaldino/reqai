# ReqAI — Índice e decisões

**Versão 2.0 | 04/12/2026 | Projeto de disciplina**

Documentação normativa v2.0, substitui o plano original de 16 semanas. Não é código implementado. Prazo informado: semana que vem (07–13/12/2026); meta interna proposta 11/12. A decisão explícita de 05/12/2026 substitui OpenAI por Gemini Developer API; `gemini-3.5-flash-lite` é apenas o padrão técnico configurável atual. Orçamento/acesso do projeto, distribuição nominal e data oficial continuam em aberto. Somente APIs externas; fake é simulação de teste, não modelo local.

| Documento | Finalidade |
|---|---|
| [PRD.md](PRD.md) | Escopo e decisões |
| [REQUIREMENTS.md](REQUIREMENTS.md) | Aceite e rastreabilidade |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Componentes e fluxo |
| [DATA_MODEL.md](DATA_MODEL.md) | Persistência multi-tenant |
| [API_CONTRACT.md](API_CONTRACT.md) | Contratos REST |
| [AI_ENGINE_SPEC.md](AI_ENGINE_SPEC.md) | Prompts, schema e validação |
| [EXPERIMENT_PROTOCOL.md](EXPERIMENT_PROTOCOL.md) | Piloto científico |
| [DESIGN.md](DESIGN.md) | UX |
| [SECURITY.md](SECURITY.md) | Controles |
| [TEST_PLAN.md](TEST_PLAN.md) | Gates |
| [BACKLOG.md](BACKLOG.md) | Sprint única |

Ordem de leitura: PRD → requisitos → arquitetura/dados/API → IA e segurança → UX/testes → backlog. Pesquisa inicia em paralelo. Em conflito, PRD v2 é fonte normativa e contrato deve ser atualizado antes de codificar. Preservados IDs RF-01–21; RF-22/23 adicionados. Aprovação formal, worker, experimentos extensos e comparação de provedores foram adiados para tornar prazo plausível. Nenhum resultado de teste ou experimento foi produzido nesta atualização.
