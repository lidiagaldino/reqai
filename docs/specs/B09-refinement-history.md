# B09 — Histórico, refinamento e reanálise

## Objetivo e rastreabilidade

Integrar a jornada de análise e refinamento prevista no B09, permitindo consultar análises de um requisito e de cada versão, incorporar esclarecimentos da equipe a uma edição manual, criar uma versão imutável e analisar essa versão novamente. Comparar a análise concluída mais recente da versão anterior com a análise da versão atual, distinguindo itens persistentes, que não reaparecem e novos sem tratar a ausência de um item como prova de melhoria.

Esta especificação atende ao B09 e aos requisitos RF-12 e RF-15, respeitando os contratos de versões imutáveis e de análise vinculada à versão (B05–B07). Cobertura relacionada: T12 e T15 do plano de testes.

## Escopo

- Exibir o histórico paginado de análises do requisito com versão, data, provedor/modelo, estado e acesso ao resultado de cada execução.
- Permitir selecionar qualquer análise histórica e consultar seu resultado vinculado ao snapshot original.
- Permitir responder às perguntas de esclarecimento de uma análise concluída e inserir perguntas/respostas no editor da história atual como conteúdo que a pessoa pode revisar antes de salvar.
- Salvar refinamentos usando o endpoint de edição existente, criando nova versão apenas quando o conteúdo mudar e tratando conflito de revisão sem descartar o texto digitado.
- Iniciar análise da versão selecionada pelo mecanismo existente; análises novas permanecem vinculadas à versão imutável enviada.
- Comparar a última análise concluída da versão anterior com a última análise concluída da versão atual. Classificar por correspondência determinística baseada em tipo e evidência literal ou informação ausente.
- Apresentar estados de histórico vazio, carregamento, paginação e erro; manter estados de erro/rate limit existentes para reanálise.

## Fora de escopo

- Aprovação automática ou humana de requisito, transições de estado, workflow de revisão, descarte de lacuna e resolução persistida fora do conteúdo versionado.
- Alteração de prompts, schemas, provedor Gemini, quotas ou execução de inferência durante implementação/testes.
- Classificação semântica por LLM, garantia de que um problema foi de fato resolvido, métricas agregadas ou funcionalidades de tarefas posteriores.
- Novas entidades/migrations para respostas: as respostas incorporadas ao editor e salvas ficam rastreáveis no snapshot da versão, com autor/data existentes.

## Decisões técnicas e contrato

- Reutilizar `GET /v1/requirements/{id}/analyses` sem `version_id` para o histórico do requisito; manter `version_id` para filtrar uma versão. A resposta e a autorização por membership já existem.
- Reutilizar `GET /v1/analyses/{id}` para abrir uma execução específica e `POST /v1/requirements/{id}/analyses` para analisar uma versão; não alterar DTOs públicos se os contratos atuais forem suficientes.
- Reutilizar `PUT /v1/requirements/{id}` com `base_version_id` e `revision` para persistir refinamentos. A história atual é base de edição mesmo quando uma versão antiga está selecionada para consulta.
- Inserir respostas identificadas por pergunta em uma seção editável do campo da história, referenciando o ID da análise de origem e sua versão. O usuário revisa/edita antes de salvar; respostas são propostas humanas e não aprovação.
- Histórico ordenado de forma compreensível e paginado usando o cursor existente. Toda análise preserva `requirement_id` e `version_id`.
- Comparação sem inferência externa: fingerprint determinístico (`issue.type` + texto normalizado de `missing_information`, ou evidências literais normalizadas). Correspondência exata indica persistência; item antigo sem par é “não reaparece / possivelmente resolvido”; item atual sem par é novo. A interface explicita a heurística e limitações.
- Análises inexistentes/falhas não são consideradas comparação válida; sem duas versões com análise concluída, informar o motivo e permitir navegação/reanálise.
- Não é necessária migration: `requirement_versions` já guarda snapshots e autor/data; `analyses` já referencia a versão e guarda resultados imutáveis.

## Segurança e integridade

- Cada chamada permanece autenticada e verifica membership no servidor. Recurso de outro workspace continua 404.
- Não enviar conteúdo histórico a Gemini sem ação explícita de análise; nenhuma chamada real durante validação automatizada.
- Concorrência usa versão-base e revisão; em 409 manter o rascunho preenchido e orientar recarregamento.
- Nunca sobrescrever versões ou análises; nunca promover sugestão de IA para requisito aceito sem revisão humana.

## Critérios de aceite verificáveis

1. O usuário consulta análises do requisito com identificação da versão e pode abrir cada resultado sem perder o vínculo com seu snapshot.
2. Ao selecionar uma pergunta de esclarecimento, a resposta pode ser incorporada ao editor; salvar alteração cria uma nova versão com autor/data e não altera o snapshot anterior.
3. Uma análise solicitada após o salvamento usa o ID da nova versão; execuções anteriores continuam disponíveis na versão de origem.
4. Com análises concluídas em duas versões consecutivas, a comparação lista itens persistentes, não reaparecidos e novos usando a heurística documentada e apresenta aviso de que não reaparecer não confirma correção ou melhoria.
5. Sem análises suficientes ou diante de falhas, a interface apresenta estado explicativo e mantém acesso ao histórico.
6. Conflito de edição mantém o texto do usuário. Usuários fora do workspace não podem listar ou abrir análises, respostas em versões ou conteúdo de requisitos.
7. Testes automatizados usam provider fake ou fixtures e verificam histórico/paginação, vínculo por versão, incorporação de esclarecimento, comparação determinística e isolamento multi-tenant.

## Plano de implementação

1. Confirmar os endpoints, modelos e testes existentes de B05–B07; não duplicar persistência nem alterar o motor Gemini.
2. Ampliar a API frontend para listar análises de todo o requisito e carregar páginas subsequentes.
3. Integrar seleção de resultado histórico, respostas de esclarecimento no editor e reanálise da nova versão.
4. Implementar a comparação determinística com aviso de interpretação e estados para dados insuficientes.
5. Adicionar testes unitários e de interface para o fluxo; estender teste backend de autorização/histórico se a cobertura atual não validar listagem agregada por requisito.
6. Executar os testes/lint/typecheck aplicáveis, revisar diff e atualizar B09 no backlog somente conforme evidência obtida.

## Pendências

- Revisão humana da heurística de correspondência e da redação “possivelmente resolvido” antes de usar comparações como evidência acadêmica.
- Revisão humana do formato textual da seção de esclarecimentos dentro da história de usuário.
