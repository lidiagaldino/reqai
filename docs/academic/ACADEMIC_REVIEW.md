# Auditoria acadêmica crítica — B12

**Data:** 07/12/2026  
**Objeto:** materiais existentes em `docs/academic/` e suas alegações sobre B01–B11, B10 e B12.  
**Estado:** auditoria documental atualizada após aprovação consolidada e cálculo semântico B10; limitações e pendências acadêmicas remanescentes registradas.

## Escopo e tratamento das evidências

A revisão confrontou `monografia.md`, `apresentacao.md`, os artefatos acadêmicos gerados, o protocolo experimental, as specs B10–B12, os exports e os caminhos de implementação relacionados às alegações de arquitetura. Na etapa anterior à aprovação, o mapa não foi aberto. Após a usuária aprovar o conjunto v2 pelo hash, o mapa foi lido para a conversão autorizada e exportado separadamente; os resultados atuais identificam a estratégia por história. Os arquivos brutos permanecem inalterados.

Os dados experimentais, gabaritos, protocolos hashados, logs e exports operacionais de origem não foram alterados. Nenhuma chamada Gemini foi feita. Os números de B11 abaixo são os registrados na spec B11, não uma repetição independente dos testes nesta auditoria. As classificações semânticas finais preservam `ai_assisted_proposal`.

## Síntese dos achados

| ID | Severidade | Estado | Achado |
|---|---|---|---|
| ACR-01 | Alta | Corrigido em `monografia.md` | As perguntas RQ1–RQ3 e a expectativa exploratória já constavam no protocolo, mas não eram apresentadas nem relacionadas claramente aos objetivos e às métricas. |
| ACR-02 | Alta | Corrigido em `monografia.md` | A redação aproximava zero-shot, few-shot e fine-tuning; a referência de Wei trata de modelos fine-tuned avaliados em tarefas zero-shot. |
| ACR-03 | Alta | Concluído com limitação | A avaliação pós-coleta usa revisão individual assistida por IA; a usuária aprovou 307 decisões de forma consolidada por hash. Não houve avaliação independente ou adjudicação; o registro é global, não 307 deliberações separadas. |
| ACR-04 | Alta | Parcialmente corrigido; limitações documentadas | BDD estrutural, cobertura parcial de regras, inventário factual e equivalência entre pares são reportados dentro dos limites do instrumento. |
| ACR-05 | Alta | Corrigido em código e teste | O cálculo de F1 retornava N/A quando não havia predições, mesmo havendo referências não correspondidas e denominador de F1 positivo. |
| ACR-06 | Alta | Cegamento encerrado após aprovação | Os materiais preservaram o cegamento até a aprovação; o mapa agora está em export separado e o relatório associa história e estratégia. |
| ACR-07 | Média | Corrigido em `monografia.md`; pendente no experimento | O registro permite auditar as chamadas observadas, mas não garante repetição textual do provider; ordem fixa, amostra e parâmetros registrados limitam a reprodução. |
| ACR-08 | Média | Corrigido parcialmente; pendente | As referências sustentam a maior parte das afirmações, mas faltam fontes teóricas para algumas escolhas e normalização bibliográfica final. |
| ACR-09 | Média | Pendente de versão final | O Markdown é um rascunho; não há template institucional nem base para declarar conformidade ABNT integral. |
| ACR-10 | Baixa | Verificado por inspeção estática | As alegações centrais de arquitetura e fluxo do produto são compatíveis com os caminhos de código examinados; os gates B11 continuam limitados conforme a spec. |

## Achados e evidências

### ACR-01 — Coerência entre problema, perguntas, hipótese, objetivos e métricas

O protocolo v2.1 registra três perguntas de pesquisa: identificação de problemas, qualidade dos critérios e comparação few-shot/zero-shot. Também registra a expectativa exploratória de possível melhora em F1 e cobertura. O relatório anterior descrevia o problema e os objetivos, mas não explicitava essas perguntas e não mostrava quais medidas poderiam respondê-las. A seção 2.2 de `monografia.md` agora reproduz as perguntas do protocolo e vincula os conceitos às medidas que existem.

Persistem limites de alinhamento:

- RQ1 depende de pareamento semântico e de precisão, recall e F1; essas métricas foram calculadas após a aprovação consolidada, com limites de amostra e método descritos abaixo.
- RQ2 inclui testabilidade semântica, mas o piloto só mede preenchimento estrutural de campos Dado/Quando/Então. Não há avaliação humana de testabilidade dos critérios.
- RQ3 fala em “melhora”, termo que excede um desenho de seis histórias, uma observação por combinação, sem teste estatístico e com uma falha. A expectativa deve permanecer exploratória e não sustenta causalidade ou superioridade.
- O protocolo está hashado no manifesto B10, mas a data compartilhada com a coleta e a ausência de registro externo não permitem chamar o estudo de pré-registrado publicamente.

O texto agora declara essas lacunas. RQ1 e os componentes mensuráveis de RQ2/RQ3 têm resultados descritivos; a testabilidade semântica de RQ2 permanece sem medida validada. Os objetivos são tratados como objetivos de pesquisa, não como resultado causal.

### ACR-02 — Fundamentação e distinção entre prompting, treinamento e inferência

As referências [2], [3], [4] e [10] são pertinentes aos temas indicados, mas a redação anterior atribuía à referência sobre Transformer suporte amplo à geração autorregressiva e aproximava o trabalho de Wei de prompting zero-shot. A seção teórica foi corrigida:

- Vaswani et al. [2] é usado para a arquitetura Transformer baseada em atenção.
- Brown et al. [3] é usado para GPT-3 e demonstrações few-shot em inferência sem atualização de gradientes naquela avaliação.
- Liu et al. [4] sustenta a discussão de métodos de prompting.
- Wei et al. [10] descreve instruction tuning/fine-tuning antes da avaliação zero-shot. O texto agora explica que “zero-shot” se refere à ausência de exemplos da tarefa na chamada avaliada, e não à ausência de treinamento anterior.

O relatório distingue pré-treinamento e fine-tuning — etapas de ajuste dos parâmetros do modelo — de inferência, que aplica o modelo disponibilizado à entrada. Em B10, o ReqAI apenas alterou instruções e exemplos no contexto; não treinou nem fez fine-tuning do modelo. Zero-shot/few-shot são justificadas como contraste exploratório com dois exemplos de desenvolvimento fora da avaliação, mantendo os demais parâmetros registrados.

Não foram adicionadas referências. Fontes existentes apoiam as afirmações revisadas, mas há lacunas bibliográficas para a justificativa das cinco dimensões da rubrica, a seleção das métricas semânticas, a confiabilidade de anotação e a avaliação humana assistida por IA. A referência [5] é uma introdução profissional/autoral, não estudo revisado por pares; [6] é documentação técnica. São fontes úteis para origem e sintaxe do BDD/Gherkin, mas não substituem uma fundamentação acadêmica de BDD. A referência [7] trata de interação humano-IA em geral e não estabelece, por si só, validade de anotação semântica nem ausência de viés de automação.

A referência de North foi tornada mais precisa ao separar a publicação original em *Better Software Magazine* (março de 2006) da publicação posterior no site do autor. O link de Wei aponta agora ao texto integral oficial no OpenReview. Nenhuma fonte bibliográfica foi inventada.

### ACR-03 — Alteração metodológica pós-coleta e revisão individual assistida por IA

As 12 tentativas B10 foram coletadas em 06/12/2026. O adendo B12 v0.1 foi aprovado em 07/12/2026, depois da coleta, e substituiu a revisão independente seguida de adjudicação pela revisão individual assistida por IA. Após declarar que revisou as classificações e justificativas, Lidia Galdino aprovou explicitamente as 307 decisões v2 pelo SHA-256 `2dc50b94f66ed1be0ea14b3e2719f1f1d66b0fdbb1a5f46b2177806a282c35a8`, sem exceções. A aprovação está no registro consolidado e habilitou a conversão de 11 respostas e cinco pares.

A mudança mantém risco de ancoragem nas sugestões da IA, viés de confirmação e expectativas retrospectivas. Não permite estimar concordância interavaliadores, porque não houve avaliação independente ou adjudicação. A rubrica B02 também teve uma revisão humana de proposta assistida e não é um padrão-ouro independente.

A aprovação consolidada é global conforme o procedimento B12 v1.0; os formulários por item permanecem pendentes para não simular 307 decisões individualizadas nos registros. A declaração explícita da usuária documenta sua aprovação do conjunto após revisão, mas o artefato não registra uma justificativa humana separada para cada item. As anotações convertidas preservam o método `single_human_ai_assisted_post_collection` e a proveniência `ai_assisted_proposal`.

### ACR-04 — Definições operacionais e validade de construto das métricas

`monografia.md` agora separa medidas estruturais de semânticas e lista a operacionalização pretendida. Permanecem as seguintes pendências do instrumento:

- **Precisão, recall e F1:** no B10, achados gerados e esperados foram pareados um a um na revisão assistida aprovada. Duplicatas não produzem TP adicional. Denominadores acompanham cada valor; denominador zero é N/A.
- **F1:** a implementação anterior propagava N/A de precisão/recall para F1 quando não havia achados gerados, mesmo com falsos negativos. Foi corrigida para `2TP/(2TP+FP+FN)`: com denominador positivo e nenhum TP, F1 é 0; com denominador zero, é N/A. O protocolo hashado não foi modificado; a definição operacional explícita foi registrada no relatório e o teste cobre ambos os casos.
- **Cobertura de critérios e regras:** critérios de referência pareados / critérios de referência e regras de referência representadas por pelo menos um critério / regras de referência, respectivamente. São medidas distintas e não uma medida geral de completude; coberturas parciais são qualificadas separadamente.
- **Sustentação dos critérios:** o schema atual usa uma única decisão booleana para “sustentado ou rotulado como hipótese”. O protocolo pede que hipóteses sejam reportadas separadamente. Portanto, a taxa combinada não permite responder quantos critérios foram sustentados versus hipotéticos; essa separação deve ser acrescentada ao instrumento antes de publicar essa interpretação.
- **Afirmações factuais sem suporte:** a taxa calculada é 9/93 sobre o inventário aprovado. A auditoria aponta possíveis unidades compostas e não demonstra exaustividade; o cálculo é reproduzível para o inventário, mas sua validade depende da segmentação adotada.
- **Equivalência entre estratégias:** as dimensões e o julgamento geral são reportados por contagem/taxa nos cinco pares. Equivalência mede semelhança, não qualidade direcional ou superioridade.
- **BDD estrutural:** a rotina verifica listas `given`/`then` não vazias e texto `when` não vazio. O resultado 24/24 não representa parsing Gherkin, testabilidade semântica, cobertura de regras ou execução de step definitions.
- **Nomenclatura da métrica factual:** o relatório usa “taxa de afirmações factuais sem suporte”, pois o instrumento conta proposições factuais sem suporte, não todos os tipos de alucinação possíveis. A tabela gerada foi alinhada a essa definição.

### ACR-05 — Defeito reproduzível no cálculo de F1

Em `research/evaluation/metrics.py`, F1 era calculado pela média harmônica dos valores de precisão e recall e retornava `None` se um deles fosse indefinido. No cenário sem previsões e com referências não correspondidas, a precisão é N/A, recall é 0 e o denominador da fórmula por contagens é positivo; o F1 correto é 0, não N/A. O cálculo unitário e a microagregação agora usam a fórmula por TP/FP/FN. `research/tests/test_experiment_metrics.py` inclui teste para esse cenário e mantém N/A quando todas as contagens são zero.

### ACR-06 — Proteção do cegamento nos materiais acadêmicos

Durante a preparação cega, o relatório não associava história e estratégia e o mapa permaneceu fechado. Após a aprovação humana, o fluxo autorizado abriu o mapa para conversão e gerou `b10-pilot-b021-20261206-revealed-blind-map.json` em `research/results/`. Os exports semânticos agora incluem resultados por história/estratégia. A saída do mapa continua separada do conjunto cego, e os exports/logs originais permanecem intactos.

### ACR-07 — Reprodutibilidade e desenho experimental

**Evidência operacional reproduzível:** o manifesto contém identificadores/versões do corpus, hashes SHA-256, modelo solicitado, versões/hashes de prompt e schema, parâmetros registrados, versão do runner, Python e limite de chamadas. O export e o log append-only preservam as tentativas. O gerador acadêmico reconcilia export JSON, CSV e log, verifica hashes e reproduz tabela, CSV, JSON e SVG sem rede.

**Limites:** o manifesto registra timeout e máximo de tokens, mas não fixa temperatura, seed ou uma revisão imutável do modelo. O provider é chamado pelo nome do modelo registrado e pode mudar de comportamento/latência. Portanto, há auditabilidade e reprodução dos cálculos sobre os mesmos artefatos, não garantia de repetir a mesma inferência. O log mostra ordem fixa das condições, sem aleatorização/contrabalançamento; há seis histórias, uma chamada por condição e uma falha. O intervalo mínimo entre timestamps UTC ficou abaixo do intervalo declarado, mas o instante monotônico de envio não foi guardado, então não se pode afirmar violação efetiva do espaçamento na chamada.

### ACR-08 — Resultados e referências bibliográficas

Os resultados operacionais B10 são consistentes com os exports: 12 tentativas Gemini reais, 11 concluídas, uma `LLM_OUTPUT_INCOMPLETE`, 42.090 tokens conhecidos em 11 tentativas e 24/24 critérios estruturalmente preenchidos. A causa da falha não pode ser determinada e HTTP 503 não pode ser confirmado. As métricas semânticas agora estão calculadas após aprovação consolidada: ZERO_SHOT lidera precisão/recall/F1, enquanto FEW_SHOT lidera cobertura de critérios/regras, sustentação e menor taxa factual sem suporte. São diferenças descritivas, sem evidência de superioridade geral.

Os resultados B11 apresentados no relatório — 83 testes API/integração, 57 testes web, 43 testes de pesquisa — constam na spec B11. Eles não foram repetidos nesta auditoria. O relatório corretamente declara percentual de coverage não medido, browser E2E, login Supabase real e inspeção visual pendentes. Não transformar esses totais em cobertura percentual nem em validação real de navegador.

As citações numeradas no corpo correspondem aos itens [1]–[10] e aparecem em ordem. As principais afirmações teóricas têm fonte compatível após as correções. A lista continua simplificada para Markdown: alguns itens não apresentam todos os dados editoriais, páginas/local de publicação quando aplicáveis ou uniformidade de acesso/data para documentos online. A escolha das dimensões da rubrica, as definições dos métricos e o processo de avaliação humana também precisam de fontes metodológicas mais específicas. Esses dados não foram preenchidos por suposição nesta revisão.

### ACR-09 — Linguagem acadêmica e normas ABNT

O texto usa tom predominantemente impessoal e diferencia evidência observada, proposta preliminar e pendência. As correções reduziram afirmações causais, generalizações e o uso amplo de “alucinação”. Devem ser preservadas expressões como “resultado estrutural”, “proposta” e “N/A” em vez de “qualidade comprovada” ou “aprovação” para classificações não revisadas.

As fontes universitárias consultadas apontam como edições atuais para normalização de trabalhos acadêmicos: NBR 14724:2024 (a PUC-SP também referencia a versão corrigida de 2025), NBR 10520:2023, NBR 6023:2025 e NBR 6028:2021; NBR 6024:2012 e NBR 6027:2012 são relevantes para seções e sumário. Ver [guia de normalização da UFES](https://biblioteca.ufes.br/publicacoes) e [manual de trabalhos acadêmicos da PUC-SP (2025)](https://www.pucsp.br/sites/default/files/download/biblioteca/2025/manual-para-elaboracao-do-trabalho-academico-com-citacoes-e-referencias-em-padrao-abnt_0.pdf).

O relatório atual é Markdown preliminar e não inclui elementos/formatação suficientes para declarar conformidade integral à NBR 14724 nem a um manual institucional. A citação numérica foi mantida de forma consistente; as referências precisam de normalização final segundo a instituição e o template que forem fornecidos. Não se declara conformidade ABNT concluída.

### ACR-10 — Aderência das afirmações de arquitetura à implementação

Inspeção estática dos principais caminhos de implementação confirma as alegações centrais de `monografia.md`:

| Afirmação acadêmica | Evidência de implementação | Avaliação |
|---|---|---|
| Supabase Auth é verificado pelo backend por JWT | `apps/api/src/reqai/api/dependencies.py` e `infrastructure/supabase_jwt.py` | Compatível; a dependência exige bearer token e valida identidade antes dos handlers protegidos. |
| Membership de workspace é verificada em operações de requisito/análise | `infrastructure/database/requirement_repository.py`, `project_repository.py` e `analysis_repository.py` | Compatível nos caminhos examinados; consultas de acesso associam membership atual e recurso, e ausência retorna not-found. A auditoria acadêmica não é certificação exaustiva de todas as rotas. |
| Versões são snapshots imutáveis, com conflito concorrente | `requirement_repository.py` e `domain/requirement.py` | Compatível: nova edição cria versão e atualiza o ponteiro/revisão; `revision` e `base_version_id` incorretos geram conflito. |
| Análise fica vinculada à versão, execução é registrada antes da inferência | `application/use_cases/analyze_requirement.py` e `infrastructure/database/analysis_repository.py` | Compatível: snapshot e membership são carregados; `prepare` reserva idempotência/quota e finaliza sua transação antes da chamada ao provider. |
| Gemini assíncrono, schema estruturado, timeout e sem continuação automática | `infrastructure/llm/gemini_provider.py` | Compatível: usa cliente async, JSON Schema/Pydantic, timeout, `automatic_continuation=False` e retry do SDK configurado em uma tentativa. |
| Refinamento e histórico preservam resultados por versão | `api/v1/routes/requirements.py`, `api/v1/routes/analyses.py`, `apps/web/features/projects/requirement-detail-page.tsx` e `apps/web/features/analysis/analysis-history.tsx` | Compatível com o fluxo B09 descrito e com os testes listados na spec B11. |
| Demo CNPJ não faz inferência real por padrão | `apps/api/src/reqai/infrastructure/demo_seed.py`, `.env.example`, `docker-compose.yml` e spec B11 | Compatível com seed sintético e provider fake configurado para demo; não usar esse fluxo como resultado experimental. |

Essa checagem confirma correspondência dos enunciados principais, não substitui os gates pendentes B11. A spec B11 registra que a jornada “E2E” executada é HTTP/FastAPI, não browser E2E; Supabase real, responsividade visual em viewports reais e percentual de coverage continuam pendentes.

## Ameaças à validade consolidadas

| Tipo | Ameaça e consequência |
|---|---|
| Interna | Ordem fixa por história, uma observação por condição, falha única e ausência de repetição deixam efeitos de ordem e variação do provider sem controle. Não permitem atribuir diferenças à presença dos exemplos. |
| Externa | Corpus sintético pequeno, em português, três categorias e um modelo solicitado restringem generalização para produção, outros domínios, idiomas, modelos e equipes. |
| Construto | Campos preenchidos não equivalem a BDD executável; a qualidade/testabilidade dos critérios, hipóteses separadas e atomicidade das afirmações não estão plenamente operacionalizadas. Gabarito e avaliação de saída têm proveniência assistida por IA e apenas uma revisão humana. |
| Conclusão | Métricas semânticas aprovadas têm denominadores variáveis e amostra pequena. Não há estimativa de incerteza, teste de significância ou base para superioridade geral, causalidade, produtividade ou impacto de uso. |
| Avaliação humana | Revisão única assistida por IA e pós-coleta, aprovada em bloco após revisão declarada pela usuária, pode causar ancoragem; não há concordância interavaliadores, avaliações independentes ou adjudicação. |

## Correções realizadas nesta auditoria

- Incluída em `monografia.md` a seção explícita de RQ1–RQ3 e hipótese exploratória, conectando as perguntas às medidas calculadas e às dimensões sem operacionalização suficiente.
- Distinguidos prompting/in-context, treinamento, fine-tuning e inferência; corrigido o uso conceitual da referência de Wei.
- Registrados o momento e o impacto da mudança metodológica e a diferença entre aprovação do método e aprovação das classificações.
- Clarificadas definições e limitações de F1, BDD, sustentação, afirmações factuais e equivalência entre pares; após aprovação, métricas semânticas foram calculadas preservando proveniência assistida.
- Substituída a designação ampla “taxa de alucinação” pela descrição operacional “taxa de afirmações factuais sem suporte” no resumo acadêmico e no gerador.
- Corrigido o cálculo de F1 e acrescentado teste unitário para ausência de previsões com referências não correspondidas.
- O mapa ficou fechado durante a revisão cega e foi revelado em arquivo separado após a aprovação explícita.
- Atualizadas as referências factuais de North e Wei e adicionada a ligação para esta revisão no README acadêmico.

## Pendências acadêmicas remanescentes

1. Se RQ2 mantiver a dimensão de testabilidade, definir uma medida semântica própria; 24/24 continua sendo apenas completude estrutural de campos.
2. Para estudo futuro, separar sustentação de hipótese, registrar evidências/caminhos por proposição e pré-definir teste de exaustividade/atomicidade do inventário factual.
3. Completar referências e normalizar o texto conforme o template institucional e as normas aplicáveis quando fornecidos.
4. Incorporar em estudo futuro modelo/provider e parâmetros imutáveis, ordem aleatória ou contrabalançada, repetições e avaliadores independentes.
5. Manter gates B11 explicitamente pendentes: browser E2E, Supabase real, inspeção visual/acessibilidade em ambiente real e cobertura percentual medida.

## Validação executada

- Suíte completa offline `PYTHONPATH=apps/api/src:. UV_CACHE_DIR=/private/tmp/reqai-uv-cache uv run --offline --project apps/api pytest research/tests -q` — **56 passaram**.
- `UV_CACHE_DIR=/private/tmp/reqai-uv-cache uv run --offline --project apps/api ruff check research/evaluation research/tests` — **All checks passed**.
- `python3 docs/academic/scripts/build_b10_artifacts.py` — regenerou dados derivados exclusivamente dos exports existentes; não fez chamadas de rede.
- `python3 docs/academic/scripts/build_b10_artifacts.py --check` — **artefatos acadêmicos conferem** com os logs e exports finais.
- `research.evaluation.assisted_review validate` — aprovação `approved`, hash v2 e contagens 11/5/307 conferidos antes da leitura do mapa.
- Schemas das anotações assistidas, pares e aprovação, exports JSON/CSV/Markdown e SVG foram validados offline.
- Nenhuma execução Gemini ou repetição; corpus congelado, protocolo hashado, log append-only e resultados experimentais de origem não foram alterados.
