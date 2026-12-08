# ReqAI: análise assistida de histórias de usuário com modelos de linguagem

## Relatório acadêmico preliminar — B12

**Versão:** 0.2, revisão acadêmica em 07/12/2026  
**Base empírica:** desenvolvimento B01–B11 e piloto `b10-pilot-b021-20261206`  
**Estado:** piloto B10 e avaliação semântica individual assistida concluídos; relatório acadêmico preliminar. A avaliação foi aprovada após a coleta e permanece limitada por amostra pequena, método assistido e ausência de avaliações independentes/adjudicação.

> Este documento é uma versão acadêmica editável em Markdown. Ele não atribui autoria individual, instituição, aprovação docente ou avaliação humana além do que está registrado nos artefatos do projeto. Valores operacionais e técnicos têm links para suas fontes reproduzíveis.

## Resumo

O ReqAI é um protótipo para apoiar a análise de histórias de usuário em português. O sistema propõe problemas, dimensões de qualidade, critérios em formato Dado/Quando/Então, riscos e perguntas de esclarecimento, mantendo as decisões sob controle humano. O desenvolvimento B01–B11 construiu autenticação, workspaces, projetos, requisitos versionados, análise por versão, histórico, refinamento e executor experimental. O piloto B10 comparou zero-shot e few-shot em seis histórias sintéticas: foram registradas 12 tentativas Gemini, 11 concluídas e uma falha `LLM_OUTPUT_INCOMPLETE`. Os 24 critérios das respostas concluídas passaram na verificação estrutural de preenchimento de Dado/Quando/Então. Em 2026-12-07, após a coleta, a usuária aprovou o conjunto v2 de avaliação semântica individual assistida por IA, vinculado ao SHA-256 documentado neste relatório. ZERO_SHOT apresentou maior precisão, recall e F1; FEW_SHOT apresentou maior cobertura de critérios e regras, sustentação, menor taxa de afirmações sem suporte, maior taxa de conclusão e menor latência observada; ZERO_SHOT consumiu menos tokens médios conhecidos e houve empate na validade BDD estrutural. Não há vencedor global nem base para causalidade ou generalização. A B11 reportou 83 testes de API, 57 de interface e 43 de pesquisa aprovados, sem percentual de cobertura medido.

**Palavras-chave:** engenharia de requisitos; grandes modelos de linguagem; engenharia de prompts; zero-shot; few-shot; BDD; Human-in-the-loop.

### Estado epistemológico das evidências

- **Registrado e reproduzível:** estados das 12 tentativas, timestamps, latências e tokens conhecidos do export B10; contagens de testes e gates reportados na spec B11.
- **Descritivo aprovado:** métricas semânticas das 11 respostas válidas e cinco comparações pareadas, com proveniência assistida por IA, hashes e denominadores preservados.
- **Pendente:** normalização acadêmica institucional, percentual de cobertura de código e validações B11 em browser/Supabase real.

## 1. Introdução

Requisitos de software são frequentemente registrados em linguagem natural. Essa forma favorece a comunicação, mas permite ambiguidades, omissões, contradições e condições difíceis de testar. A engenharia de requisitos trata da elicitação, análise, especificação, validação e gestão dessa informação ao longo do ciclo de vida [1].

O ReqAI foi desenvolvido como um protótipo acadêmico para apoiar a revisão de histórias de usuário. Sua função é sugerir pontos de atenção e exemplos verificáveis; não substitui analistas, não aprova requisitos e não certifica segurança. A saída do modelo é uma proposta associada à versão imutável da história analisada.

Este relatório consolida o que foi implementado e observado em B01–B12. A parte experimental apresenta resultados operacionais e semânticos do B10. A revisão semântica individual assistida por IA e sua aprovação consolidada ocorreram depois da coleta, como alteração metodológica explicitamente registrada.

## 2. Problema, justificativa e objetivos

### 2.1 Problema

Histórias de usuário podem omitir regras, misturar objetivos e conter termos sem limites observáveis. Essas falhas tornam estimativa, implementação e teste sujeitos a interpretações diferentes. No escopo deste projeto, o problema pesquisado é se um assistente baseado em LLM consegue produzir propostas estruturadas para apoiar a análise de histórias, sob critérios explícitos de evidência e sem retirar do time a decisão sobre o requisito.

O piloto permite avaliar a operação do executor, a estrutura das respostas e, após a aprovação humana consolidada do conjunto cego, métricas semânticas descritivas contra os gabaritos congelados. A qualidade de construto e a generalização permanecem limitadas pelo método e pela amostra.

### 2.2 Perguntas de pesquisa e hipótese documentadas

O protocolo experimental v2.1, datado de 06/12/2026 e hashado no manifesto do piloto, registra três perguntas: **RQ1:** quais problemas o modelo identifica corretamente? **RQ2:** os critérios produzidos são corretos, completos e testáveis? **RQ3:** few-shot melhora os resultados em relação a zero-shot? O protocolo também registra a expectativa exploratória de que few-shot possa melhorar F1 e cobertura. A documentação disponível não caracteriza essa expectativa como hipótese estatística confirmatória nem como pré-registro público.

Para tornar a relação com as medidas explícita, RQ1 foi explorada por pareamento semântico e precisão, recall e F1; RQ2 foi explorada por cobertura de critérios/regras e sustentação. A testabilidade semântica não tem métrica validada: 24/24 significa apenas preenchimento estrutural de Dado/Quando/Então. RQ3 recebe comparação descritiva após aprovação das classificações; com seis histórias, uma execução por condição e sem teste de significância, as diferenças não autorizam conclusão causal ou de superioridade. A ordem dos prompts foi fixa, sem aleatorização ou contrabalanceamento.

O manifesto B10 inclui o hash do protocolo entre as fontes congeladas e foi criado na mesma data da coleta. Isso permite verificar qual texto foi associado à execução, mas não prova registro externo anterior à coleta ou revisão independente do desenho.

### 2.3 Justificativa

Uma análise estruturada pode tornar lacunas e perguntas mais visíveis durante refinamento. Zero-shot fornece a condição sem exemplos demonstrativos; few-shot permite observar o comportamento com dois exemplos dev mantidos fora da amostra de avaliação. A comparação é justificada como contraste exploratório de duas configurações de prompt, mantendo modelo, schema e parâmetros registrados, não como teste suficiente de efeito causal. A utilidade do estudo depende de rastreabilidade entre histórias, prompts, versões, saídas e avaliações; por isso, o projeto preserva artefatos append-only, hashes e gabaritos separados das respostas do modelo.

### 2.4 Objetivo geral

Desenvolver e documentar um protótipo que apoie a análise de histórias de usuário e descrever um piloto exploratório, reproduzível e limitado, de geração zero-shot e few-shot.

### 2.5 Objetivos específicos

1. Implementar o fluxo de autenticação, workspace compartilhado, projeto e requisito versionado.
2. Produzir análises estruturadas com evidências, hipóteses, riscos e perguntas, vinculadas à versão analisada.
3. Permitir refinamento manual, nova versão, reanálise e consulta ao histórico.
4. Preservar prompts, schema, modelo, parâmetros, latência, tokens conhecidos e falhas no executor da pesquisa.
5. Comparar operacionalmente duas estratégias de prompting sobre seis histórias sintéticas congeladas.
6. Calcular e reportar métricas semânticas somente após aprovação humana explícita do conjunto versionado por hash, com exceções rastreáveis, conforme o procedimento B12 pós-coleta.

## 3. Fundamentação teórica

### 3.1 Engenharia de requisitos

Engenharia de requisitos organiza processos e artefatos usados para compreender necessidades, registrar requisitos e avaliar se a especificação representa o que o sistema deve fazer. A ISO/IEC/IEEE 29148 descreve processos e itens de informação relacionados a requisitos ao longo do ciclo de vida [1]. No ReqAI, essa preocupação aparece como rastreabilidade entre requisito funcional, critério de aceite, versão da história, análise e teste.

Histórias em linguagem natural não são consideradas completas apenas por terem uma estrutura textual reconhecível. O protótipo avalia cinco dimensões ordinais — clareza, completude, consistência, testabilidade e atomicidade — e registra evidências textuais ou informação ausente. As pontuações produzidas pelo modelo são argumentos para revisão, não uma medida objetiva de qualidade nem um gabarito.

### 3.2 Grandes modelos de linguagem

O artigo *Attention Is All You Need* apresenta uma arquitetura de transdução baseada exclusivamente em atenção [2]. Modelos autorregressivos de linguagem, como o GPT-3 estudado por Brown et al., estimam continuações condicionadas ao contexto e podem ser avaliados com instruções e demonstrações textuais [3]. Essa geração pode produzir texto estruturado, mas a forma da saída não constitui garantia de verdade, suporte ou consistência; por isso, aplicações em engenharia de requisitos requerem validação e avaliação próprias [3, 9].

Revisões sobre LLMs em engenharia de requisitos relatam aplicações em análise, elicitação e especificação, ao lado de desafios de confiabilidade e avaliação [9]. No ReqAI, a geração é cercada por validação Pydantic e verificações determinísticas de dimensões, referências e evidências literais. Falhas de schema, truncamento e evidência inválida são tratadas como falhas da análise, sem reparo silencioso ou fallback.

### 3.3 Engenharia de prompts

Engenharia de prompts organiza instruções, exemplos e estrutura da entrada para condicionar uma tarefa durante a inferência [4]. Isso se distingue do treinamento: pré-treinamento e eventual fine-tuning ajustam parâmetros do modelo em etapas do fornecedor; inferência aplica o modelo já disponibilizado a uma entrada e produz uma resposta. Em B10 não houve treinamento nem fine-tuning pelo ReqAI: zero-shot e few-shot variaram o contexto textual da chamada, sem atualização de pesos. A análise de modelos fine-tuned para tarefas zero-shot de Wei et al. trata de um modelo que passou por fine-tuning antes da avaliação zero-shot, não é sinônimo de prompting zero-shot [10].

O prompt operacional do ReqAI define o papel do modelo, restringe a análise ao snapshot recebido, trata texto de usuário como dado não confiável, exige evidência ou lacuna explícita e especifica o formato JSON. O executor registra versão e hash de prompt e schema. Assim, a unidade experimental pode ser reproduzida a partir dos artefatos, embora a resposta ainda possa variar entre chamadas.

### 3.4 Zero-shot e few-shot

No prompting zero-shot, a chamada não inclui demonstrações de entrada/saída; no few-shot, exemplos rotulados são incluídos no contexto. Brown et al. documentam few-shot em inferência sem atualização de gradientes ou fine-tuning naquela avaliação [3]. Wei et al. estudam modelos fine-tuned para tarefas zero-shot, o que ilustra que “zero-shot” descreve a ausência de exemplos da tarefa na inferência e não necessariamente a ausência de treinamento anterior [10].

No piloto B10, `ZERO_SHOT` usa o prompt v2 sem exemplos demonstrativos; `FEW_SHOT` acrescenta dois exemplos dos dados dev do B02. Ambas as condições usam o modelo solicitado `gemini-3.5-flash-lite`, schema v1 e os mesmos parâmetros declarados no manifesto. Portanto, as estratégias diferem intencionalmente no conteúdo de demonstração do prompt. Isso não permite concluir superioridade geral a partir de seis histórias e uma execução por condição.

### 3.5 BDD e critérios Dado/Quando/Então

Behavior-Driven Development (BDD) usa conversas sobre exemplos de comportamento para aproximar linguagem de negócio e verificação. O artigo introdutório de North apresenta BDD como uma forma de orientar a conversa de desenvolvimento para comportamento observável [5]. Gherkin estrutura cenários com contexto (`Given`), evento (`When`) e resultado (`Then`); em ferramentas como Cucumber, esses passos podem ser ligados a definições executáveis [6].

O ReqAI gera critérios com campos `given`, `when` e `then`. A métrica disponível no B10 só verifica que esses campos são não vazios. Não foi executado parser Gherkin, integração dos critérios com step definitions ou avaliação humana da testabilidade. Assim, o resultado é validade estrutural mínima, não conformidade completa com BDD.

### 3.6 Human-in-the-loop

Human-in-the-loop (HITL) mantém pessoas envolvidas na interpretação, revisão e decisão sobre saídas de sistemas de IA. Diretrizes de interação humano-IA discutem a necessidade de apresentar capacidades e limites, permitir correções e apoiar o usuário quando a IA erra [7].

No produto, as análises são propostas que podem orientar edição manual; não há aprovação automática. No B10, o planejamento original de revisão independente/adjudicação foi substituído pelo adendo B12 v0.1, aprovado após a coleta, para revisão humana individual assistida por IA. A usuária declarou ter revisado as classificações e justificativas e aprovou o conjunto consolidado por hash. O registro representa essa decisão global, não 307 deliberações separadas nos formulários, nem avaliações independentes, concordância interavaliadoras ou adjudicação. As propostas podem ancorar a revisora; essa limitação e a proveniência `ai_assisted_proposal` são mantidas nos resultados.

## 4. Metodologia

### 4.1 Desenvolvimento do sistema

O desenvolvimento foi organizado por backlog e especificações rastreáveis, com critérios de aceite ligados aos requisitos funcionais e testes. A implementação evoluiu em fatias: bootstrap e identidade (B01–B03), workspaces e conteúdo versionado (B04–B05), motor de análise (B06–B07), CLI experimental (B08), refinamento/histórico (B09), auditoria e demo (B11). A B12 organiza os resultados, sem alterar o comportamento do produto.

Os testes cobrem níveis unitário, integração e jornada HTTP. Os testes experimentais usam provedores fake, exceto os dados já preservados em B10. B11 também documentou gates ainda pendentes em navegador e autenticação real. A meta de 80% de cobertura não foi medida e não é reportada como atingida.

### 4.2 Pesquisa experimental

O estudo é exploratório e descritivo. O desenho planejou uma tentativa zero-shot e uma few-shot por cada uma das seis histórias. As chamadas foram sequenciais, com intervalo mínimo de 60 segundos declarado e limite total de 12. A execução persistida alterna as condições em ordem fixa por história, sem aleatorização ou contrabalançamento; não houve repetição automática. A análise separa medidas operacionais observáveis de medidas semânticas que dependem de julgamento humano.

A comparação não foi dimensionada para inferência estatística. Há uma observação por combinação história/estratégia, uma única falha e uma amostra sintética pequena. O relatório descreve diferenças observadas sem atribuir causalidade ou generalizar para outros modelos, domínios ou equipes. A metodologia de escopo, planejamento, execução, análise e apresentação segue a orientação de experimentação em engenharia de software de Wohlin et al. [8].

## 5. Arquitetura e tecnologias

O ReqAI usa um monólito modular com frontend Next.js/TypeScript, API FastAPI/Python e PostgreSQL com SQLAlchemy/Alembic. Supabase Auth fornece identidade; o backend valida JWT e membership de workspace em cada acesso. As camadas separam API, aplicação, domínio e infraestrutura. O adaptador Gemini `google-genai` permanece na infraestrutura, ao lado do provider fake determinístico.

O motor persiste a execução antes da inferência, não mantém transação aberta durante a chamada e vincula a análise ao snapshot imutável da versão. O fluxo síncrono usa timeout configurável, idempotência, quota no modo real e validação estrita de schema. Não há fila ou worker no MVP. As saídas guardam resultado validado ou erro sanitizado, não texto bruto de falha.

A CLI B08 lê o corpus congelado, prepara pares de execução, registra eventos append-only e produz exports JSON/CSV/Markdown. A avaliação humana tem schemas próprios e material cego separado do mapa interno. O modo fake serve para desenvolvimento e demonstração e é excluído de métricas de desempenho.

Fontes internas: [arquitetura](../ARCHITECTURE.md), [spec do motor de IA](../AI_ENGINE_SPEC.md), [contrato da API](../API_CONTRACT.md), [protocolo experimental](../EXPERIMENT_PROTOCOL.md), [modelo de dados](../DATA_MODEL.md) e [segurança](../SECURITY.md).

## 6. Dataset, rubrica e desenho experimental

### 6.1 Dataset e gabaritos

O B02 contém histórias sintéticas em português, com **2 exemplos de desenvolvimento** e **6 histórias de avaliação**: duas simples, duas complexas e duas problemáticas. As histórias de desenvolvimento são usadas como exemplos do prompt few-shot e não integram o split de avaliação. O pacote está na versão 0.2.1; o conteúdo dos gabaritos foi preservado como versão 0.2.0.

O conjunto possui oito registros de referência e uma rubrica ordinal v1.0. As dimensões são CLARITY, COMPLETENESS, CONSISTENCY, TESTABILITY e ATOMICITY, cada uma em escala de 1 a 5 ou N/A justificado. O protocolo não agrega as cinco dimensões em um score geral. Os gabaritos guardam achados, evidências, regras, critérios, riscos, perguntas e limitações esperadas.

O manifesto registra estado `frozen`, hashes SHA-256 e a proveniência `ai_assisted_proposal`. As referências têm uma revisão humana individual, identificada de forma pseudônima e marcada como aprovada no registro B02. O próprio manifesto registra que não houve segunda avaliadora, concordância interavaliadoras ou adjudicação. Essa aprovação de gabarito não equivale à avaliação das saídas B10.

### 6.2 Condições e protocolo

| Elemento | Configuração registrada |
|---|---|
| Experimento | `b10-pilot-b021-20261206` |
| Provedor/modelo solicitado | Gemini / `gemini-3.5-flash-lite` |
| Estratégia E1 | ZERO_SHOT, prompt `v2-zero-shot` |
| Estratégia E2 | FEW_SHOT, prompt `v2-b02-dev-few-shot-v1`, com dois exemplos dev |
| Amostra de avaliação | 6 histórias sintéticas; mesmos IDs nas duas estratégias |
| Chamadas planejadas/registradas | 12 (uma por história e estratégia) |
| Schema | v1; mesmo hash nas duas estratégias |
| Parâmetros declarados | timeout 60 s; máximo 2.000 tokens de saída |
| Repetições automáticas | nenhuma |

Hashes completos de corpus, rubrica, prompt e schema estão no [manifesto B10](../../research/experiments/runs/b10-pilot-b021-20261206/manifest.json). O gerador acadêmico confirma os hashes do manifesto antes de recalcular tabelas e gráficos. A configuração registrada inclui timeout e máximo de tokens de saída, mas não fixa temperatura, seed ou revisão imutável do modelo; portanto, os arquivos permitem auditar a chamada preservada, mas não garantem reproduzir a mesma amostragem ou texto.

### 6.3 Avaliação semântica e estado da revisão

O protocolo-base previa duas avaliações independentes e adjudicação. Para este piloto, o adendo B12 v0.1 foi aprovado em 2026-12-07, após a coleta, e adotou avaliação humana individual assistida por IA. Depois de revisar as classificações propostas e suas justificativas, Lidia Galdino aprovou em bloco as 307 decisões técnicas cegas v2 sem exceções. A aprovação está vinculada ao SHA-256 `2dc50b94f66ed1be0ea14b3e2719f1f1d66b0fdbb1a5f46b2177806a282c35a8`, com origem `explicit_user_confirmation`. As 11 anotações e cinco avaliações de pares convertidas preservam `ai_assisted_proposal` e o método pós-coleta; não representam avaliações independentes, concordância ou adjudicação. A revisão usa o inventário aprovado de 93 afirmações factuais, nove classificadas sem suporte. A atomicidade e exaustividade desse inventário continuam como ameaça à validade. Após a aprovação, o mapa de cegamento foi revelado em arquivo próprio; o relatório apresenta resultados por história e estratégia.

## 7. Resultados

### 7.1 Resultados operacionais B10 — observados

O manifesto identifica `is_fake=false`, provedor Gemini e 12 chamadas planejadas. O log contém 12 tentativas terminais: **11 concluídas e uma falha**. A tentativa falha foi registrada como `LLM_OUTPUT_INCOMPLETE`, após 5.241 ms. O esquema do evento não preserva status HTTP, `finish_reason` nem tokens dessa falha; portanto, a causa específica não pode ser determinada e não há evidência para confirmar ocorrência HTTP 503.

| Estratégia | Tentativas | Concluídas | Falhas | Latência média (ms) | Mediana (ms) | Tokens totais conhecidos | Tokens desconhecidos | BDD estrutural |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ZERO_SHOT | 6 | 5 | 1 | 9.665,833 | 4.992,000 | 12.611 | 1 tentativa | 11/11 |
| FEW_SHOT | 6 | 6 | 0 | 4.383,833 | 4.319,500 | 29.479 | 0 | 13/13 |
| Total | 12 | 11 | 1 | 7.024,833 | 4.662,000 | 42.090 | 1 tentativa | 24/24 |

Latências incluem tentativas concluídas e falhas. A contagem de tokens total é somente a soma dos valores conhecidos; uma tentativa zero-shot não tem tokens registrados. Assim, o total de zero-shot é incompleto. A figura abaixo ilustra o estado das tentativas por estratégia.

![Estado das tentativas B10 por estratégia](figures/b10-status-by-strategy.svg)

A verificação BDD encontrou `given`, `when` e `then` não vazios em todos os 24 critérios das 11 respostas concluídas. É validação estrutural; não demonstra que os critérios são semanticamente corretos, suficientes ou executáveis.

![Latência média e mediana B10 agregadas por estratégia, sem identificação por história](figures/b10-latency-by-strategy.svg)

Os timestamps UTC persistidos registram intervalo mínimo de **59,740924 s**, frente aos 60 s declarados, com um intervalo de parede abaixo do configurado por 0,259076 s. O log não contém o instante monotônico da chamada ao provider, portanto não permite decidir se o espaçamento efetivo da requisição violou o limite.

Tabela completa, CSV e JSON gerados: [relatório reproduzível](tables/b10-operational-summary.md), [CSV](data/b10-operational-summary.csv) e [JSON](data/b10-operational-summary.json). O gerador usa o export JSON existente, confere cada tentativa contra o CSV e o `executions.jsonl` append-only e não reproduz textos das histórias ou respostas.

### 7.2 Métricas semânticas aprovadas — descritivas

Os valores a seguir são microagregados das anotações aprovadas após a coleta. Cada célula informa valor e numerador/denominador; denominador zero resulta em N/A. A métrica factual é apresentada como taxa de afirmações factuais sem suporte, não como medida de todo tipo de alucinação.

| Estratégia | Precisão | Recall | F1 | Cobertura de critérios | Cobertura de regras | Sustentação | BDD estrutural | Afirmações sem suporte |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ZERO_SHOT (n=5 respostas) | 0,833 (5/6) | 0,385 (5/13) | 0,526 (10/19) | 0,269 (7/26) | 0,481 (13/27) | 0,455 (5/11) | 1,000 (11/11) | 0,146 (6/41) |
| FEW_SHOT (n=6 respostas) | 0,800 (4/5) | 0,250 (4/16) | 0,381 (8/21) | 0,324 (11/34) | 0,576 (19/33) | 0,846 (11/13) | 1,000 (13/13) | 0,058 (3/52) |

No conjunto das 11 respostas avaliadas, as contagens microagregadas são TP=9, FP=2 e FN=20, correspondendo a precisão 9/11, recall 9/29 e F1 18/40. A cobertura de critérios é 18/60; cobertura de regras, 32/60; sustentação, 16/24; e afirmações sem suporte, 9/93. BDD estrutural é 24/24.

Por estratégia, ZERO_SHOT apresentou valores maiores de precisão, recall e F1. FEW_SHOT teve maior cobertura de critérios e regras, maior sustentação e menor taxa de afirmações sem suporte. Ambas preencheram estruturalmente todos os campos BDD. Esses resultados descrevem a amostra e não são uma conclusão de superioridade geral.

#### Comparação semântica dos cinco pares

| Dimensão | Equivalentes / pares | Taxa |
|---|---:|---:|
| Issues | 3/5 | 0,600 |
| Critérios | 1/5 | 0,200 |
| Perguntas | 3/5 | 0,600 |
| Riscos | 5/5 | 1,000 |
| Equivalência geral | 1/5 | 0,200 |

Equivalência entre dois resultados não determina qual estratégia tem melhor desempenho. A tabela completa por estratégia, categoria e história, os valores por par e os denominadores estão no [relatório final reproduzível](../../research/results/b10-pilot-b021-20261206.md) e em [b10-semantic-summary.csv](data/b10-semantic-summary.csv).

Cobertura de regra continua significando presença de representação por pelo menos um critério associado. As qualificações de cobertura parcial são registradas separadamente e não alteram a definição binária nem seus numeradores/denominadores. Critérios sustentados e critérios explicitamente classificados como hipótese permanecem agregados no campo booleano previsto pelo schema; não se interpreta essa taxa como separação entre as duas classes.

### 7.3 Resultados técnicos B11 — observados

Os valores desta subseção são os resultados registrados na [spec B11](../specs/B11-quality-demo.md) e no backlog; não foram executados novamente durante a preparação documental B12.

| Área | Evidência reportada na B11 | Estado |
|---|---|---|
| API e integração PostgreSQL | 83 testes passaram; inclui jornada HTTP e testes PostgreSQL; uma advertência de depreciação Starlette/httpx no TestClient | Gate automatizado passou |
| Frontend | 57 testes Vitest em 15 arquivos; ESLint, typecheck e build passaram | Gate automatizado passou |
| Pesquisa | 43 testes; validador B02 e Ruff passaram | Gate automatizado passou |
| Banco/configuração | Alembic upgrade executado duas vezes em PostgreSQL descartável; Compose config válido | Gate automatizado passou |
| Jornada crítica | OWNER e MEMBER analisam, refinam, criam nova versão, reanalisam e consultam histórico; conta externa recebe 404 | Teste de fronteira HTTP passou |
| Cobertura de código | Ferramenta/provedor não configurado | Percentual não medido |
| Browser E2E e Supabase | Não havia runner de navegador nem ambiente de autenticação real no ambiente B11 | Pendentes |
| Revisão visual real | viewport desktop/móvel e validação manual assistiva não executadas | Pendente |
| Segurança da demo | `.env` ignorados, bundle sem chaves privadas identificadas; modo fake padrão; seed local sem análise automática | Revisão automatizada/documental reportada |

As evidências e comandos estão em [spec B11](../specs/B11-quality-demo.md), [TEST_PLAN](../TEST_PLAN.md) e [BACKLOG](../BACKLOG.md). A meta de 80% de cobertura não foi verificada numericamente.

## 8. Discussão

Os resultados demonstram a execução real do protocolo operacional em 12 chamadas registradas e a produção de respostas estruturadas em 11 delas. A revisão semântica aprovada permite reportar diferenças descritivas entre as duas estratégias. A instrumentação preservou falha e latência, mas não todos os sinais do provider necessários para diagnosticar a tentativa incompleta. O intervalo curto entre timestamps UTC é um alerta de rastreabilidade; sem timestamp monotônico de invocação não se deve atribuir a causa ao executor ou ao provider.

ZERO_SHOT teve precisão de 0,833, recall de 0,385 e F1 de 0,526, superiores aos valores FEW_SHOT de 0,800, 0,250 e 0,381. FEW_SHOT teve maior cobertura de critérios (0,324 contra 0,269), cobertura de regras (0,576 contra 0,481), sustentação (0,846 contra 0,455) e menor taxa de afirmações sem suporte (0,058 contra 0,146). BDD estrutural empatou em 1,000. Operacionalmente, FEW_SHOT concluiu 6/6 e teve latência média 4.383,833 ms; ZERO_SHOT concluiu 5/6 e teve média 9.665,833 ms. A média de tokens totais conhecidos foi menor em ZERO_SHOT (2.522,2 por tentativa conhecida, n=5) que em FEW_SHOT (4.913,167, n=6), mas o token count da falha zero-shot é desconhecido. Não há vencedor global: os resultados são descritivos, têm denominadores diferentes em semântica e não permitem afirmar que uma estratégia seja melhor, mais eficiente ou mais confiável em geral.

A validade estrutural BDD de 24/24 informa que o formato básico foi preenchido nas saídas concluídas. Não responde se os cenários representam corretamente as regras, cobrem os casos necessários ou seriam bons testes. A equivalência geral dos pares foi positiva em 1/5; esse resultado mede semelhança entre respostas e não indica superioridade de condição.

No sistema, as proteções de tenant, versionamento, validação determinística e preservação do histórico reduzem efeitos de uma resposta inconsistente. Ainda assim, a análise da IA é consultiva. A avaliação semântica humana é necessária para medir utilidade e suporte factual, em consonância com o papel de supervisão humana no desenho de interação [7].

## 9. Ameaças à validade e limitações

### 9.1 Validade de construto

- A validade BDD computada é um teste de campos não vazios, não parsing ou execução Gherkin.
- O gabarito B02 recebeu revisão individual com proposta assistida por IA; não houve segundo parecer ou adjudicação. Isso limita sua independência como padrão de referência.
- Métricas semânticas resultam de revisão humana individual assistida por IA após a coleta; não substituem avaliação independente, não têm concordância interavaliadoras e não foram adjudicadas.
- A taxa de afirmações factuais depende da atomicidade e exaustividade do inventário aprovado; um inventário composto pode alterar o denominador.
- A contagem de tokens zero-shot está incompleta em uma falha, e latência é métrica operacional influenciada por fatores externos.

### 9.2 Validade interna

- Há uma execução por história e condição, sem repetição para estimar variabilidade; a ordem fixa não foi aleatorizada ou contrabalançada.
- Uma chamada zero-shot falhou; conclusão diferencial entre estratégias não pode ser interpretada causalmente.
- As duas estratégias usam prompts diferentes por desenho, pois few-shot acrescenta exemplos; outros efeitos do contexto não foram isolados.
- O intervalo de requisição é inferido de timestamps UTC de parede, não do relógio monotônico do instante de envio.

### 9.3 Validade externa

- Corpus pequeno, sintético, em português e limitado a três categorias. Não representa diretamente requisitos de produção, domínios regulados ou outras línguas.
- Um modelo solicitado e uma configuração; resultados não generalizam para outros modelos, versões, parâmetros ou provedores.
- O protótipo não foi validado longitudinalmente com equipes usando o produto em trabalho real.

### 9.4 Validade de conclusão e reprodutibilidade

- A comparação semântica aprovada é descritiva, com denominadores variáveis; não há estimativa de incerteza, teste de significância ou base para causalidade/superioridade.
- O fornecedor pode variar respostas e latência; o manifesto, hashes e JSONL preservam a execução observada, não garantem reprodução textual da mesma resposta.
- Status HTTP, `finish_reason` e tokens não estavam registrados para uma tentativa incompleta; uma ocorrência 503 não pode ser confirmada.
- B11 não mediu percentual de cobertura, não executou browser E2E nem login Supabase real. Os resultados da interface são Vitest/jsdom, e não validação visual em dispositivos.

## 10. Trabalhos futuros

1. Em estudo futuro, planejar repetições, ampliar o corpus e usar avaliações independentes com protocolo de concordância/adjudicação definido antes da coleta.
2. Melhorar o inventário factual com unidades atômicas, caminhos de origem e uma regra versionada de exaustividade; revisar separadamente classificação de hipótese e sustentação.
3. Registrar campos de provider relevantes (como HTTP status e finish reason sanitizados) em novas execuções, sem inferir retroativamente valores ausentes em B10.
4. Validar interação real em navegador, autenticação Supabase, acessibilidade e viewports móveis.
5. Avaliar uso com participantes e tarefas representativas, mediante protocolo e aprovação institucional adequados antes de coletar dados pessoais.
6. Revisar o formato acadêmico final conforme normas e modelo institucional quando forem fornecidos.

## 11. Conclusão do piloto B10

B01–B11 produziram uma aplicação demonstrável e uma execução experimental real; B12 consolidou a avaliação semântica assistida após aprovação humana do conjunto hashado. O B10 registrou 12 tentativas, 11 respostas estruturadas, uma saída incompleta e validade estrutural em 24/24 critérios. As métricas semânticas variam por dimensão: ZERO_SHOT liderou precisão, recall e F1; FEW_SHOT liderou cobertura, sustentação e menor taxa de afirmações sem suporte; houve empate em BDD. A comparação dos cinco pares encontrou equivalência geral em um par. FEW_SHOT teve melhor conclusão e menor latência observada, enquanto ZERO_SHOT teve menos tokens médios entre tentativas com tokens conhecidos. Com seis histórias, uma execução por combinação, ordem fixa, uma falha e revisão individual assistida por IA pós-coleta, essas diferenças não comprovam causalidade ou superioridade geral. O relatório mantém explícitos os limites da rubrica, do inventário factual e da instrumentação; não houve avaliação independente nem adjudicação.

## Referências

1. INTERNATIONAL ORGANIZATION FOR STANDARDIZATION; INTERNATIONAL ELECTROTECHNICAL COMMISSION; IEEE. **ISO/IEC/IEEE 29148:2018 — Systems and software engineering: Life cycle processes: Requirements engineering.** 2. ed. 2018. [Página oficial ISO](https://www.iso.org/standard/72089.html).
2. VASWANI, Ashish et al. **Attention Is All You Need.** In: *Advances in Neural Information Processing Systems 30*. 2017. [Anais NeurIPS](https://proceedings.neurips.cc/paper/7181--attention-is-all-you-need).
3. BROWN, Tom B. et al. **Language Models are Few-Shot Learners.** In: *Advances in Neural Information Processing Systems 33*. 2020. [Anais NeurIPS](https://proceedings.neurips.cc/paper/2020/hash/1457c0d6bfcb4967418bfb8ac142f64a-Abstract.html).
4. LIU, Pengfei et al. **Pre-train, Prompt, and Predict: A Systematic Survey of Prompting Methods in Natural Language Processing.** *ACM Computing Surveys*, v. 55, n. 9, 2023. [DOI: 10.1145/3560815](https://doi.org/10.1145/3560815).
5. NORTH, Dan. **Introducing BDD.** Publicado originalmente em *Better Software Magazine*, março de 2006; versão no site do autor publicada em 20 set. 2006. [Artigo do autor](https://dannorth.net/blog/introducing-bdd/).
6. CUCUMBER. **Gherkin Reference.** Documentação oficial, consultada em 06 dez. 2026. [Referência](https://cucumber.io/docs/gherkin/reference/).
7. AMERSHI, Saleema et al. **Guidelines for Human-AI Interaction.** In: *Proceedings of the 2019 CHI Conference on Human Factors in Computing Systems*. 2019, p. 1–13. [DOI: 10.1145/3290605.3300233](https://doi.org/10.1145/3290605.3300233).
8. WOHLIN, Claes et al. **Experimentation in Software Engineering.** Springer, 2012. [DOI: 10.1007/978-3-642-29044-2](https://doi.org/10.1007/978-3-642-29044-2).
9. HEMMAT, Arshia; SHARBAF, Mohammadreza; KOLAHDOUZ-RAHIMI, Shekoufeh; LANO, Kevin; TEHRANI, Sobhan Y. **Research directions for using LLM in software requirement engineering: a systematic review.** *Frontiers in Computer Science*, v. 7, art. 1519437, 2025. [DOI: 10.3389/fcomp.2025.1519437](https://doi.org/10.3389/fcomp.2025.1519437).
10. WEI, Jason et al. **Finetuned Language Models Are Zero-Shot Learners.** In: *International Conference on Learning Representations (ICLR)*. 2022. [Texto integral no OpenReview](https://openreview.net/pdf?id=gEZrGCozdqR).

## Apêndice A — Reprodução dos resultados operacionais

Execute na raiz:

```sh
python3 docs/academic/scripts/build_b10_artifacts.py
python3 docs/academic/scripts/build_b10_artifacts.py --check
```

O segundo comando valida igualdade byte a byte com as saídas geradas. A ferramenta confere todos os hashes B02/protocolo gravados no manifesto da execução antes de escrever. Fontes: [manifesto B10](../../research/experiments/runs/b10-pilot-b021-20261206/manifest.json), [log append-only](../../research/experiments/runs/b10-pilot-b021-20261206/executions.jsonl), [packet cego](../../research/evaluation/blind/b10-pilot-b021-20261206/README.md) e [relatório B10 original](../../research/results/b10-pilot-b021-20261206.md).
