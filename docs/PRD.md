# ReqAI — Product Requirements Document (PRD)

**Versão 2.0 | 04/12/2026 | Projeto de disciplina**

Instituição: IFSP — Campus Pirituba, ADS. Autoras: Bianca da Cruz Galdino, Lidia Galdino e Karolina Hana Tutida Gotto.

## 1. Decisões e objetivo
Projeto de disciplina, entrega na próxima semana (07–13/12/2026; data exata pendente). Planejamento interno assume demo pronta em 11/12. Três integrantes, atribuições ainda não definidas. Backend Python/FastAPI, frontend Next.js/TypeScript, PostgreSQL/Supabase, Gemini Developer API como provedor real via API externa. A escolha anterior por OpenAI foi substituída pela decisão explícita de migração registrada em 05/12/2026. Modelo é configurável; o padrão técnico proposto está em [AI_ENGINE_SPEC.md](AI_ENGINE_SPEC.md). Orçamento e acesso do projeto continuam pendentes. Arquitetura local demonstrável; publicação externa opcional. As escolhas de frontend, banco, papéis e prazo interno são propostas técnicas, não novas exigências do professor.

## 2. Problema e valor
Histórias ambíguas, incompletas e pouco testáveis geram retrabalho. ReqAI identifica lacunas, gera BDD, sugere riscos e perguntas, mantendo a decisão com a equipe. Público: POs, analistas, desenvolvedores e QAs. Não substitui especialista, não certifica segurança nem implementa código.

## 3. Jornada
Autenticar → criar ou acessar workspace compartilhado → cadastrar projeto e história → analisar com Gemini → visualizar qualidade, problemas, critérios BDD, riscos e perguntas → revisar e editar história → reanalisar nova versão. Histórico básico é preservado. Saída de IA permanece proposta; aprovação formal é extensão.

## 4. Escopo da entrega
P0 = entrega mínima; P1 = se houver tempo; P2 = futuro. IDs originais são preservados; RF-22/23 acrescentados. Ver [REQUIREMENTS.md](REQUIREMENTS.md).

| ID | Requisito | Prioridade |
|---|---|---|
| RF-01 | Login/logout | P0 |
| RF-02 | Membros criam/listam/consultam/editam projetos; OWNER exclui logicamente (B05 explícita; preserva conteúdo e versões) | P0; restauração P2 |
| RF-03 | Cadastrar e consultar histórias | P0 |
| RF-04 | Nova versão imutável ao editar | P0 |
| RF-05 | Solicitar análise síncrona com estado de carregamento | P0 |
| RF-06 | Detectar ambiguidades, lacunas e inconsistências | P0 |
| RF-07 | Avaliar cinco dimensões de qualidade | P0 |
| RF-08 | Gerar BDD com origem e evidência | P0 |
| RF-09 | Riscos e mitigação proposta | P0 |
| RF-10 | Perguntas de esclarecimento | P0 |
| RF-11 | Persistir respostas e dispensas individualmente | P1 |
| RF-12 | Editar história/contexto e reanalisar | P0 |
| RF-13 | Revisão estruturada de critérios/riscos | P1 |
| RF-14 | Aprovação formal com bloqueios | P2 |
| RF-15 | Histórico básico de versões e análises | P0 |
| RF-16 | Falha sanitizada e nova tentativa explícita | P0 |
| RF-17 | Copiar/exportar Markdown ou Gherkin identificado como proposta | P1 |
| RF-18 | Comparação visual de versões | P2 |
| RF-19 | Executar piloto experimental via script | P0 acadêmico |
| RF-20 | Relatório descritivo do piloto | P0 acadêmico |
| RF-21 | Exclusão self-service e expurgo automatizado | P2; remoção administrativa documentada P0 |
| RF-22 | Criar/listar workspace, acessar por membership | P0 |
| RF-23 | Owner adiciona membro existente por e-mail e remove membro | P0 |

## 5. Regras de negócio
RN-01: workspace é fronteira de autorização; projeto pertence a um workspace, história a projeto. RN-02: análise referencia snapshot imutável incluindo contexto efetivo. RN-03–06: resultados são propostas; origem EXPLICIT/INFERRED/SUGGESTED, nunca promover hipótese automaticamente. RN-07: perguntas devem ficar visíveis; não há aprovação formal no P0. RN-08: editar cria nova versão, preserva histórico. RN-09: registrar modelo, prompt, latência, tokens quando disponíveis. RN-10: riscos potenciais, não fatos. RN-11: resposta inválida não é sucesso. RN-12: história não é instrução privilegiada. RN-13: somente dados sintéticos ou autorizados. RN-14: autoria de alterações e análises registrada. RN-15: OWNER administra membership; MEMBER cria/edita projetos e histórias e analisa; ambos leem conteúdo compartilhado. Não permitir remover último owner. Sem edição simultânea; conflito de versão retorna 409.

## 6. Requisitos não funcionais
RNF-01 autorização por workspace a cada requisição; RNF-02 segredos no backend; RNF-03 aviso de envio externo e logs sem conteúdo; RNF-04 validação de schema e limites; RNF-05 medir latência CRUD; RNF-06 timeout configurado; RNF-07 idempotência e retry explícito; RNF-08 IDs de correlação e métricas; RNF-09 adaptador Gemini isolado; RNF-10 testes críticos obrigatórios (80% cobertura é meta, não gate desta semana); RNF-11 teclado/labels/foco; RNF-12 português e estados de UI; RNF-13 piloto versionado; RNF-14 limite de chamadas e tokens configurado antes de habilitar chamadas reais.

## 7. Aceite da entrega
Dois usuários do mesmo workspace visualizam a mesma história; terceiro sem vínculo recebe 404. História sintética gera análise real válida com todos os blocos; falha não perde história; edição gera versão e análise independentes. Demo local reproduzível, README com configuração, testes de autorização/schema/fluxo central, resultados reais do piloto com limitações. Caso chave/orçamento impeça inferência, demo fake explicitamente identificada e requisito de integração real não atendido. Não declarar metas científicas atingidas sem evidência.

## 8. Pesquisa e roadmap
Piloto descritivo de 6 histórias de teste, 2 exemplos separados de desenvolvimento, um modelo Gemini, zero-shot vs few-shot, uma execução por combinação (12 análises planejadas, condicionadas a acesso, limites e autorização). Sem alegação de significância estatística. Estudo humano, comparação de modelos e pipeline múltiplo futuros. Cronograma em [BACKLOG.md](BACKLOG.md); protocolo em [EXPERIMENT_PROTOCOL.md](EXPERIMENT_PROTOCOL.md).

## 9. Pendências
Data exata, dedicação e responsáveis, modelo acessível, chave e orçamento autorizado, hospedagem, política institucional. Não habilitar chamadas pagas antes de aprovação de limite. Referências de base: Pressman e Maxim (2016), Sommerville (2019); Gherkin, INVEST e ISO/IEC/IEEE 29148 como fontes a consultar.
