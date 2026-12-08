# ReqAI — Requisitos e critérios de aceite

**Versão 2.0 | 04/12/2026 | Projeto de disciplina**

Fonte: [PRD.md](PRD.md). P0 salvo indicação. Cada teste tem ID estável.

| RF | Critério de aceite | Teste |
|---|---|---|
| 01 | JWT válido dá acesso; inválido/expirado recebe 401; logout limpa sessão local | T01 |
| 02 | Membro cria, consulta e edita projeto; OWNER exclui logicamente dentro do workspace; projeto removido/externo recebe 404, MEMBER recebe 403 ao excluir; conteúdo histórico é preservado | T02 |
| 03 | Título e história não vazios criam requisito e versão 1 atomicamente | T03 |
| 04 | Mudança efetiva gera nova versão; revisão concorrente obsoleta recebe 409 | T04 |
| 05 | POST síncrono registra execução, chama adaptador fora da transação e retorna resultado terminal; chave repetida não duplica chamada | T05 |
| 06 | Achados tipados com evidência literal ou lacuna; lista vazia permitida | T06 |
| 07 | Cinco dimensões únicas com escala ordinal e justificativa | T07 |
| 08 | BDD com Dado/Quando/Então não vazios e origem; hipótese explícita | T08 |
| 09 | Riscos com impacto, severidade justificada e mitigação | T09 |
| 10 | Perguntas associadas a achados válidos | T10 |
| 11 P1 | Resposta humana registrada sem alterar snapshot anterior | T11 |
| 12 | Edição manual incorpora respostas no texto/contexto e nova análise usa versão nova | T12 |
| 13 P1 | Revisar itens sem alterar resposta bruta; trilha de decisão | T13 |
| 14 P2 | Aprovação formal somente após revisão e resolução de bloqueios | T14 |
| 15 | Histórico acessível por membros, com autor, data e versão | T15 |
| 16 | Erro terminal sanitizado; retry cria execução distinta | T16 |
| 17 P1 | Copiar/exportar saída marcada proposta não aprovada | T17 |
| 18 P2 | Comparar versões sem alterar conteúdo | T18 |
| 19 | Script lê fixtures e salva manifesto/execuções/falhas | T19 |
| 20 | Relatório com denominadores, métricas e limitações | T20 |
| 21 P2 | Exclusão self-service; P0 tem procedimento administrativo | T21 |
| 22 | Criador vira OWNER em transação; lista apenas workspaces com membership | T22 |
| 23 | OWNER adiciona usuário registrado e remove MEMBER; MEMBER não administra; último OWNER protegido | T23 |

Estados: análise PENDENTE → PROCESSANDO → CONCLUIDA/FALHA; P0 síncrono registra PENDENTE e PROCESSANDO na mesma transação inicial. Sem aprovação no P0: versão é rascunho com ou sem análise. Execução interrompida vira FALHA após deadline; não reenviar automaticamente. Revisão humana P0 consiste em ler e editar a história; resultados nunca rotulados como aprovados. Contexto do projeto é copiado para snapshot; alteração posterior exige atualização de versão antes de analisar. Revalidar membership antes de retornar resultado. Ver [API_CONTRACT.md](API_CONTRACT.md), [TEST_PLAN.md](TEST_PLAN.md) e [DATA_MODEL.md](DATA_MODEL.md).
