# Kit de agentes ReqAI

Extraia o ZIP na raiz do projeto. Contém AGENTS.md, CLAUDE.md, 12 skills com cópias idênticas para Codex e Claude Code, e docs v2 preservados. Se já tiver arquivos locais alterados, compare antes de sobrescrever. Reinicie a sessão do agente na raiz.

Codex: invoque `$reqai-spec-driven` ou descreva a tarefa. Claude Code: `/reqai-spec-driven` ou descrição natural. Exemplo: “Planeje B01 usando reqai-spec-driven e reqai-architecture. Leia docs e gere a spec, sem implementar.” Depois: “Implemente B01 conforme a spec, use fake, execute testes e reporte evidências.”

As skills são instruções, não código executável nem controles de segurança automáticos. Nenhuma credencial, modelo específico ou orçamento foi definido. O kit não implementa o aplicativo.

Ao editar uma skill, sincronize a cópia nos dois diretórios. `docs/` foi copiado sem alteração. Fontes de formato: https://developers.openai.com/api/reference/cli e https://code.claude.com/docs/en/skills .
