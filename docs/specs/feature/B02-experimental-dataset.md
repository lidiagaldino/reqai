# B02 — Dataset experimental, rubrica e gabarito
- Status atual: pacote congelado 0.2.1; conteúdo dos gabaritos aprovado como 0.2.0; rubrica 1.0
- RF/T/S relacionados: RF-19, T19 e T20 como dependência documental; B02 prepara fixtures, sem implementar CLI ou métricas de B08.
- Objetivo e contexto: manter dataset sintético em português para avaliação exploratória de análise de histórias, com revisão pré-experimental individual permitida pela metodologia 2.1 e sem inferência de pesquisa nesta tarefa.
- Dentro do escopo: 2 exemplos de desenvolvimento few-shot; 6 itens de avaliação (2 simples, 2 complexos e 2 problemáticos); gabaritos de referência; rubrica e protocolo humano; schemas JSON; manifesto SHA-256; validador e testes de integridade; atualização do backlog.
- Fora do escopo: chamadas Gemini, execução de experimento fake, prompts finais, CLI, avaliação automática de respostas, métricas/resultados, coleta de histórias reais, alteração de contratos da API e antecipação de B08/B10. Testes automatizados podem usar provider fake determinístico isolado para validar o executor.
- Dependências e decisões pendentes: modelo, limite de chamadas e autorização Gemini continuam separados. A revisora pseudônima `reviewer-01` aprovou as oito referências em 2026-12-06; não houve revisão independente, concordância ou adjudicação. A proveniência assistida por IA permanece registrada.

## Aceite
- Dado o protocolo B02, quando o corpus for carregado, então há exatamente 2 amostras dev e 6 amostras test, com distribuição 2 SIMPLE, 2 COMPLEX e 2 PROBLEMATIC.
- Dado qualquer amostra, quando o validador validar seu JSONL e schema, então ids, campos, locale, categoria e conteúdo obrigatório são aceitos; registro malformado ou campo extra é rejeitado.
- Dado o arquivo de referências, quando sua integridade for validada, então todo sample_id corresponde a uma amostra e cada evidência citada é substring literal da fonte indicada; ids e referências locais são únicos e resolvíveis.
- Dadas as seis histórias de avaliação e os dois exemplos dev, quando a separação for verificada, então não há domínio repetido, história/título duplicado nem amostra de avaliação dentro do conjunto dev.
- Dado o gabarito, quando revisado pelo modo individual, então uma revisora pseudônima registra aprovação por item; o sistema registra a ausência de concordância interavaliadoras/adjudicação sem alegar consenso.
- Dado o manifesto, quando os arquivos mudarem, então o teste detecta hash divergente e exige atualizar a versão/hash antes de congelar o dataset.
- Dada a suíte da pesquisa, quando executada, então valida somente os artefatos locais sem inicializar provedor, acessar rede ou executar inferência.

## Contrato e dados
- `research/datasets/dev.jsonl`: 2 pares de desenvolvimento, em domínios distintos dos itens de avaliação.
- `research/datasets/evaluation.jsonl`: 6 histórias sintéticas em pt-BR, 2 por categoria.
- `research/datasets/story.schema.json`: schema JSON para uma história de entrada, alinhado aos campos do protocolo e ao snapshot descrito em `AI_ENGINE_SPEC.md`.
- `research/annotations/references.jsonl`: regras, problemas esperados, critérios BDD, riscos, perguntas e rubrica ordinal de cada amostra. IDs de problemas, critérios, riscos, perguntas e regras são locais estáveis com prefixo do sample_id.
- `research/annotations/annotation-protocol.md`: instruções de anotação independente, evidência literal, adjudicação, versionamento, congelamento e registro de desacordo.
- `research/annotations/reference.schema.json`: schema JSON para os gabaritos candidatos.
- `research/annotations/quality-rubric-v1.md`: snapshot normativo versionado da rubrica oficial, versão 1.0.
- `research/manifest.json`: pacote 0.2.1, conteúdo 0.2.0, contagens, hashes, protocolo 2.1, anotação 1.1, rubrica 1.0, modalidade/revisora pseudônima, limitações metodológicas e estado `frozen`.
- Validação usa Pydantic v2 e verificações de integridade adicionais: distribuição, unicidade global, relações e citação literal. O schema JSON versionado é comparado com o schema gerado pelos modelos de validação.
- O conteúdo dos gabaritos 0.2.0 foi aprovado por uma revisora humana e congelado no pacote 0.2.1. A proveniência permanece `ai_assisted_proposal`; não há avaliação independente, concordância interavaliadoras nem adjudicação. `expected_rules` representa fatos explícitos no texto/contexto; lacunas não recebem citação fabricada.

## Segurança e privacidade
- Todas as histórias são inventadas e não contêm pessoas, credenciais ou dados institucionais reais.
- Histórias e contexto serão tratados futuramente como dados não confiáveis; o conteúdo não altera instruções do avaliador.
- Não usar dados do conjunto de avaliação como exemplos few-shot. Não enviar qualquer conteúdo ao Gemini nesta tarefa.
- As regras de negócio inferidas nos critérios devem ser marcadas como INFERRED/SUGGESTED e acompanhadas de hipótese; apenas fatos diretamente sustentados podem ser EXPLICIT.

## Plano
1. Inspecionar a especificação e os artefatos atuais; registrar B02 e seus limites.
2. Criar schemas, oito histórias sintéticas separadas por papel experimental e gabaritos candidatos alinhados à taxonomia e contrato AI Engine.
3. Documentar rubrica e revisão pré-experimental individual, com assistência de IA declarada e limitação metodológica explícita.
4. Implementar validador sem rede, manifesto e testes de estrutura, relações, citação literal, partição e hashes.
5. Atualizar instruções de pesquisa/backlog com o estado e as pendências humanas; executar os testes aplicáveis e registrar evidências.

## Evidências
- Histórico 0.1.4: a revisão humana havia sido declarada concluída, mas foi invalidada para os oito registros alterados na proposta 0.2.0.
- Estado inicial após a revisão assistida 0.2.0: textos/partição preservados, rubrica 1.0 versionada e hasheada; os oito registros e o manifesto estavam `pending_human_review` antes da aprovação individual e do freeze 0.2.1.
- `uv run --project apps/api python research/dataset_validation.py`: passou; 2 dev, 6 evaluation (2 simples, 2 complexas, 2 problemáticas), sem inferência.
- `uv run --project apps/api python -m pytest research/tests -q --tb=short`: 35 testes passaram.
- `uv run --project apps/api python -m ruff check research/experiments research/evaluation research/tests research/dataset_validation.py`: passou.
- Freeze 0.2.1: a usuária confirmou a aprovação das oito referências da versão de conteúdo 0.2.0 pela rubrica 1.0; registro pseudônimo `reviewer-01`, 2026-12-06. Nenhum outro avaliador ou adjudicador foi registrado.
- O hash semântico do conteúdo das referências e hashes dos dois JSONL de histórias permanecem iguais aos da versão de conteúdo aprovada; verificação executada pelo validador.
- Verificação final do freeze via `uv`: validador passou; 38 testes passaram; Ruff passou. Nenhuma chamada Gemini foi executada.
- Nenhuma inferência Gemini ou de pesquisa foi executada nesta etapa.
