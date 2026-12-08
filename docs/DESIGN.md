# ReqAI — Design e UX

**Versão 2.0 | 04/12/2026 | Projeto de disciplina**

## Direção
SaaS acadêmico limpo e responsivo; fundo neutro, texto escuro, primária índigo #4F46E5, atenção âmbar, erro vermelho e sucesso verde com texto/ícone além da cor. Next.js + Tailwind/shadcn/ui propostos; fontes de sistema. Espaçamento 4/8/16/24px. Sem gráficos complexos.

| Rota | Conteúdo P0 |
|---|---|
| /login | Login/cadastro via Auth |
| /workspaces | Lista e criar workspace |
| /w/[w] | Projetos e membros; gestão para OWNER |
| /w/[w]/p/[p] | Lista de histórias, criar projeto/história |
| /w/[w]/p/[p]/r/[r] | Editor, versão, histórico e botão analisar |
| mesma tela/aba análise | Resumo, qualidade, achados, BDD, riscos, perguntas |

Wireframe: cabeçalho com seletor de workspace e usuário; sidebar projetos/histórias; área principal editor de título, história e contexto; painel de resultados em abas. Em celular, empilhar. Mostrar versão e autor, origem dos critérios, evidência literal, severidade justificada; rubrica 1–5/N/A, não percentual de confiança. Perguntas orientam edição manual. Banner “Sugestões da IA — revise antes de implementar”. Não mostrar botão Aprovar nesta entrega. Estado vazio, carregando com botão desabilitado, erro com retry explícito, resultado sem achados, sem permissão, contexto desatualizado. Foco/labels/contraste e teclado; não usar somente cor. Aviso antes da primeira análise: conteúdo enviado à API Gemini; usar apenas dados sintéticos ou autorizados, sem inserir dados confidenciais. Sem tela de laboratório, exportação ou comparação visual obrigatória.
