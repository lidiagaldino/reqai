# Roteiro de apresentação e demonstração — B12

## Objetivo

Apresentar o problema, o protótipo ReqAI e o piloto experimental como um estudo exploratório. Mostrar evidências reais de operação e testes sem apresentar saídas do modelo como corretas ou aprovadas. Duração sugerida: 8–10 minutos, ajustável ao tempo concedido.

## Sequência sugerida

| Tempo | Parte | Mensagem e material |
|---:|---|---|
| 0:00–1:00 | Problema | Histórias incompletas e ambíguas dificultam entendimento e teste. O ReqAI organiza sugestões para revisão humana. |
| 1:00–2:00 | Objetivos e limites | Mostrar que a análise é proposta, as versões são imutáveis e a IA não aprova histórias. |
| 2:00–3:00 | Arquitetura | Navegador Next.js → API FastAPI → PostgreSQL; identidade Supabase; provider Gemini isolado; CLI B08 e artifacts experimentais. |
| 3:00–4:00 | Método e dados | B02 congelado: 2 exemplos dev e 6 histórias test; rubrica 1.0; E1 zero-shot vs E2 few-shot. |
| 4:00–5:30 | Resultados B10 | Exibir resultados operacionais e semânticos aprovados: 12 tentativas, 11 concluídas, uma falha e métricas descritivas por estratégia; destacar os limites de amostra e de avaliação assistida. |
| 5:30–8:30 | Demonstração CNPJ | Login local, projeto e história sintéticos, análise fake identificada, edição/refinamento, nova versão e histórico. |
| 8:30–9:30 | B11 e limitações | 83 API, 57 web, 43 pesquisa segundo a spec B11; cobertura percentual não medida; browser E2E e Supabase real pendentes. B10 usa revisão individual assistida aprovada após a coleta, sem avaliação independente ou adjudicação. |
| 9:30–10:00 | Fechamento | Apresentar os líderes descritivos por dimensão e deixar explícito que a amostra não permite causalidade ou superioridade geral. |

## Demonstração: CNPJ Alfanumérico

O roteiro usa o seed sintético da B11 e o provider fake. Nenhum CNPJ real deve ser digitado. Nenhuma chamada Gemini é necessária.

1. Configure `LLM_MODE=fake` no `.env` raiz para Docker Compose, ou em `apps/api/.env` para execução direta no host.
2. Inicie a API e o frontend conforme [README do projeto](../../README.md#demo-sintética-cnpj-alfanumérico). Crie/registre uma conta local no Supabase configurado e entre na aplicação; o seed exige um usuário interno já sincronizado.
3. Prepare os dados pelo CLI documentado no README, usando o e-mail da conta de demonstração. O comando cria workspace/projeto/requisito fictícios, é idempotente e não cria análises.
4. Abra o workspace e o projeto **CNPJ Alfanumérico**. Leia a história e o contexto sintéticos; explique que representam um requisito ilustrativo de aceitação de identificadores no cenário futuro, sem usar cadastro de empresa real.
5. Solicite análise e confirme visualmente que a UI marca o resultado como **fake**. A resposta é determinística para demonstração e não é evidência do piloto B10.
6. Edite manualmente a história ou contexto, salve como nova versão, e abra o histórico para comparar vínculo entre versão e análise. Não apresente a edição como decisão automática da IA.
7. Encerre destacando que a validação visual/browser foi registrada como pendente na B11, portanto a demonstração deve ser ensaiada no ambiente e dispositivo usados na apresentação.

## Dados e mensagens para a apresentação

- Referência conceitual do formato: [documentação técnica da Receita Federal sobre CNPJ alfanumérico](https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/documentos-tecnicos/cnpj). O seed contém somente conteúdo sintético e não reproduz identificador de pessoa ou empresa.
- O piloto B10 usa histórias sintéticas do B02; a demo CNPJ não faz parte do conjunto experimental e não pode ser contada como nova amostra.
- O resultado de 24/24 se refere apenas à presença de campos Dado/Quando/Então nas respostas B10 concluídas. Não é medida semântica.
- Métricas semânticas foram calculadas após aprovação humana consolidada da revisão assistida, vinculada ao SHA-256 registrado no fechamento B12. A mudança metodológica ocorreu após a coleta; não houve duas avaliações independentes, concordância interavaliadoras ou adjudicação.
- O relatório encontrou líderes diferentes por dimensão: ZERO_SHOT em precisão, recall e F1; FEW_SHOT em cobertura, sustentação, menor taxa de afirmações sem suporte, conclusão e latência; ZERO_SHOT em menor média de tokens conhecidos; empate em BDD estrutural. Não há vencedor global.
- Os cinco pares completos tiveram equivalência geral em 1/5; equivalência mede semelhança e não superioridade.
- Apresente o intervalo 59,740924 s como intervalo entre timestamps UTC, não como prova de espaçamento efetivo da requisição. HTTP 503 não está confirmado nos artefatos.
- Consulte o [relatório final B10](../../research/results/b10-pilot-b021-20261206.md), a [tabela acadêmica](tables/b10-operational-summary.md) e o [fechamento metodológico](../specs/B12-b10-semantic-closeout.md).
- Tabelas e gráficos podem ser regenerados com `python3 docs/academic/scripts/build_b10_artifacts.py`.

## Perguntas previstas

**O ReqAI substitui analistas ou QA?** Não. Gera propostas e perguntas; a equipe revisa e decide.

**O few-shot foi melhor?** Não há vencedor global. Os resultados descritivos favorecem estratégias diferentes por dimensão; há seis histórias e uma falha, sem repetição nem teste de significância.

**Por que BDD 24/24 se não houve análise semântica?** O indicador verifica somente campos não vazios. Não confirma comportamento correto ou execução em Gherkin.

**A falha zero-shot foi causada por quota ou HTTP 503?** Os artefatos só registram `LLM_OUTPUT_INCOMPLETE`; não preservam status HTTP, `finish_reason` ou tokens. A causa é desconhecida.

**O sistema tem 80% de cobertura?** Essa era uma meta, mas não havia ferramenta de coverage configurada. Não há percentual medido.

**Quem avaliou as respostas B10?** A usuária aprovou em bloco, após revisão das classificações propostas e justificativas, o conjunto identificado pelo hash v2. A proveniência assistida por IA foi mantida; isso não representa avaliadoras independentes ou adjudicação. Os formulários base permanecem pendentes por desenho, enquanto o registro consolidado é a fonte de aprovação.
