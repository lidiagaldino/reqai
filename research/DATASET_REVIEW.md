# Revisão B02 — pacote congelado 0.2.1 (conteúdo dos gabaritos 0.2.0)

**Estado:** referências aprovadas por revisora humana única; pacote congelado.
**Corpus:** pacote 0.2.1 congelado; conteúdo aprovado 0.2.0; oito referências frozen.
**Rubrica:** versão 1.0, snapshot da seção 3 de docs/AI_ENGINE_SPEC.md.
**Execução:** nenhuma chamada Gemini ou execução experimental foi feita. Testes automatizados fake não produziram evidência de pesquisa.

## Resumo semântico das alterações

Os textos, títulos, contextos, IDs de amostra, categorias e partições dos
dois arquivos de histórias foram preservados. Foram revisados somente os
gabaritos e metadados de proveniência/rubrica. Cada score avalia a história
com seu contexto pela rubrica oficial; problemas do gabarito estão listados
separadamente e não reduzem a qualidade do requisito.

| História | Problemas do requisito | Problemas/correções do gabarito |
|---|---|---|
| B02-DEV-001 | Limites do requisito: valor, unidade, operador no limiar e prazo não estão definidos. A pontuação avalia essa lacuna; a proposta agora explicita igualdade sem escolher regra. | A versão anterior não tinha cenário explícito para leitura igual ao limiar. O critério C01 usava comparação estrita sem base; agora isso é tratado como decisão pendente. |
| B02-DEV-002 | O contexto já condicionava a confirmação à disponibilidade no momento da confirmação. O risco de concorrência decorre da disputa técnica pela mesma reserva. | O gabarito anterior cobria somente sucesso. Agora contém cenário de indisponibilidade na confirmação, sem inventar mensagem de erro. |
| B02-EVAL-001 | A duração de 14 dias não fixa fuso/instante-limite; a disponibilidade também pode sofrer disputa concorrente. | A versão anterior não tinha ambiguidade temporal nem risco de empréstimos simultâneos; ambos são acrescentados sem converter o prazo em 14 × 24 horas. |
| B02-EVAL-002 | A fórmula/fonte da taxa não aparece. A faixa numérica é explícita; mensagens de erro permanecem não especificadas. | C02 antes citava regra de cartão ativo como evidência do aumento exato. A evidência agora é o trecho da história. Foram adicionados limites inclusivos, fora da faixa e risco de duplicidade. |
| B02-EVAL-003 | Faltavam resultados definidos para aceitar oferta, reservar a vaga durante a janela e revalidar elegibilidade. | O gabarito agora cobre rejeições de elegibilidade, período, limite e duplicidade. As três lacunas do ciclo de oferta são issues explícitos, sem resultado inventado. |
| B02-EVAL-004 | Os prazos precisam de calendário/fuso/fronteira; acompanhar decisão não define estados consultáveis. | O gabarito anterior dizia que a liderança/financeiro aprovava, confundindo aprovação exigida com garantida, e não cobria acompanhamento. Agora descreve encaminhamento, decisão pendente, rejeição/reenvio, prazo e duplicidade. |
| B02-EVAL-005 | Elegibilidade, critério de decisão, prazo e efeito sobre saldo não estão definidos. | Foi removido saldo positivo como precondição não sustentada. Ver saldo e enviar solicitação são critérios separados; perguntas cobrem elegibilidade e autoridade de aprovação. |
| B02-EVAL-006 | História e contexto mantêm janelas conflitantes; solicitação e execução da ativação têm timing indefinido. | A versão anterior escolhia implicitamente o contexto. Agora nenhuma fonte tem precedência; o critério explicita bloqueio da execução antes da instalação concluída e separa solicitação de ativação. |

As referências antigas marcadas approved foram invalidadas nos oito
registros revisados. revision_provenance é ai_assisted_proposal; isso
não é aprovação humana nem inferência do sistema avaliado.

## Histórias e gabaritos

### B02-DEV-001 — Alerta de irrigação por baixa umidade

**Partição/categoria:** dev / development_example.
**Domínio:** agricultura de precisão.
**Rubrica/proveniência/status:** 1.0 / ai_assisted_proposal / frozen. Revisora pseudônima reviewer-01; aprovação em 2026-12-06.

**História original**

> Como produtora rural, quero receber um alerta quando a umidade do solo estiver baixa e receber esse aviso rapidamente, para decidir quando irrigar a plantação.

**Contexto original**

> O painel exibirá alertas para a pessoa responsável pela área monitorada. A leitura é coletada por um sensor instalado em cada área. O limiar que define umidade baixa é configurado pela pessoa responsável, mas o sistema não possui um valor inicial definido.

**Regras esperadas**

- **B02-DEV-001-R01:** O painel exibirá alertas para a pessoa responsável pela área monitorada. Evidência: confirmed_rule B02-DEV-001-R01: “O painel exibirá alertas para a pessoa responsável pela área monitorada.”.
- **B02-DEV-001-R02:** A leitura é coletada por um sensor instalado em cada área. Evidência: confirmed_rule B02-DEV-001-R02: “A leitura é coletada por um sensor instalado em cada área.”.
- **B02-DEV-001-R03:** O limiar que define umidade baixa é configurado pela pessoa responsável, mas o sistema não possui um valor inicial definido. Evidência: confirmed_rule B02-DEV-001-R03: “O limiar que define umidade baixa é configurado pela pessoa responsável, mas o sistema não possui um valor inicial definido.”.

**Ambiguidades e lacunas esperadas**

- **B02-DEV-001-I01 — VAGUENESS/HIGH.** O gatilho do alerta usa baixa sem limite nem regra de igualdade verificáveis.
  - Evidência: story: “baixa”.
  - Falta: Valor, unidade e operador de comparação no limite (menor que ou menor ou igual) que definem umidade baixa.
  - Impacto: Leituras no limiar podem produzir comportamentos diferentes se a comparação não for definida.
  - Encaminhamento proposto: Definir limiar, unidade e operador com a pessoa responsável; não assumir valores nem prazo.
- **B02-DEV-001-I02 — VAGUENESS/MEDIUM.** Rapidamente não define um tempo de resposta observável.
  - Evidência: story: “rapidamente”.
  - Falta: Prazo máximo entre a leitura do sensor e a exibição do alerta.
  - Impacto: Não é possível verificar se a entrega do alerta atende à expectativa.
  - Encaminhamento proposto: Definir um prazo mensurável para a exibição do alerta.

**Critérios de aceite esperados**

- **B02-DEV-001-C01 — Exibir alerta conforme o limiar configurado (INFERRED).**
  - Dado: Uma área possui sensor instalado e a pessoa responsável configurou o limiar e a regra de comparação
  - Quando: A leitura satisfaz a condição configurada para umidade baixa
  - Então: O painel da pessoa responsável exibe um alerta para a área
  - Evidência: story: “receber um alerta quando a umidade do solo estiver baixa”; confirmed_rule B02-DEV-001-R01: “O painel exibirá alertas para a pessoa responsável pela área monitorada.”.
  - Hipóteses: Valor, unidade, operador de comparação e prazo de entrega continuam pendentes; nenhum foi presumido..
  - Issues relacionados: B02-DEV-001-I01, B02-DEV-001-I02.
- **B02-DEV-001-C02 — Aplicar a regra aprovada quando a leitura iguala o limiar (SUGGESTED).**
  - Dado: Uma área possui limiar configurado e a leitura do sensor é igual a esse limiar
  - Quando: O sistema avalia a leitura no limite
  - Então: O alerta segue o operador de comparação explicitamente configurado; não se presume inclusão ou exclusão do limite
  - Evidência: confirmed_rule B02-DEV-001-R03: “O limiar que define umidade baixa é configurado pela pessoa responsável, mas o sistema não possui um valor inicial definido.”.
  - Hipóteses: A pessoa responsável ainda precisa definir se a comparação inclui igualdade; o critério não escolhe valor, unidade nem prazo..
  - Issues relacionados: B02-DEV-001-I01.

**Riscos esperados**

- **B02-DEV-001-K01 — OPERATIONAL/MEDIUM.** Um limiar, operador de comparação ou atraso inadequado pode levar a decisões de irrigação fora do momento desejado.
  - Impacto: A pessoa responsável pode agir com base em alerta tardio ou em leitura classificada de forma diferente no limite.
  - Justificativa: O texto não define o valor, a unidade, a regra para igualdade nem o prazo de entrega.
  - Mitigação proposta: Validar limiar, unidade, operador e prazo com a pessoa responsável antes do uso operacional.
  - Issues relacionados: B02-DEV-001-I01, B02-DEV-001-I02.

**Perguntas esperadas**

- **B02-DEV-001-Q01 (bloqueante sugerida; B02-DEV-001-I01):** Qual valor, unidade e operador (menor que ou menor ou igual) definem umidade baixa para cada área?
- **B02-DEV-001-Q02 (não bloqueante sugerida; B02-DEV-001-I02):** Qual é o prazo máximo esperado entre a leitura e a exibição do alerta?

**Scores e justificativas da qualidade do requisito**

| Dimensão | Score | Justificativa |
|---|---:|---|
| CLARITY | 3 | A interpretação geral é provável, mas baixa e a regra de igualdade no limite permanecem vagas. |
| COMPLETENESS | 2 | Faltam regra verificável do limiar e prazo de alerta, condições centrais do resultado esperado. |
| CONSISTENCY | 5 | Não há regra conflitante entre história e contexto. |
| TESTABILITY | 2 | Sem limiar, operador e prazo, o gatilho e a rapidez não podem ser avaliados objetivamente. |
| ATOMICITY | 5 | A história mantém um único objetivo: receber alerta para decidir quando irrigar. |

**Limitações registradas**

- Valor, unidade, regra de igualdade e prazo são decisões ausentes; não inventar esses dados.

**Leitura crítica: requisito versus gabarito**

- Requisito: Limites do requisito: valor, unidade, operador no limiar e prazo não estão definidos. A pontuação avalia essa lacuna; a proposta agora explicita igualdade sem escolher regra.
- Gabarito: A versão anterior não tinha cenário explícito para leitura igual ao limiar. O critério C01 usava comparação estrita sem base; agora isso é tratado como decisão pendente.

**Revisão humana individual — reviewer-01**

| Revisora (pseudônimo) | Data | Rubrica | Decisão | Escopo |
|---|---|---|---|---|
| reviewer-01 | 2026-12-06 | 1.0 | aprovada | Esta referência |

**Divergências e adjudicação:** revisão individual; não houve comparação interavaliadoras nem adjudicação. divergence_assessment é not_assessed_single_reviewer; lista vazia de referências não significa divergência resolvida.

Aprovação desta história — reviewer-01: aprovada em 2026-12-06; freeze autorizado.
---

### B02-DEV-002 — Comprar ingresso para uma sessão

**Partição/categoria:** dev / development_example.
**Domínio:** cinema e venda de ingressos.
**Rubrica/proveniência/status:** 1.0 / ai_assisted_proposal / frozen. Revisora pseudônima reviewer-01; aprovação em 2026-12-06.

**História original**

> Como espectadora autenticada, quero comprar um ingresso para uma sessão com assento disponível e ver o valor total antes de confirmar, para assistir ao filme. Após a confirmação, o sistema deve reservar o assento selecionado e exibir o ingresso com um código QR.

**Contexto original**

> A compra só pode ser confirmada se o assento selecionado continuar disponível no momento da confirmação. Cada ingresso fica vinculado a uma sessão, a um assento e a uma pessoa.

**Regras esperadas**

- **B02-DEV-002-R01:** A compra só pode ser confirmada se o assento selecionado continuar disponível no momento da confirmação. Evidência: confirmed_rule B02-DEV-002-R01: “A compra só pode ser confirmada se o assento selecionado continuar disponível no momento da confirmação.”.
- **B02-DEV-002-R02:** Cada ingresso fica vinculado a uma sessão, a um assento e a uma pessoa. Evidência: confirmed_rule B02-DEV-002-R02: “Cada ingresso fica vinculado a uma sessão, a um assento e a uma pessoa.”.
- **B02-DEV-002-R03:** O valor total deve ser mostrado antes da confirmação da compra. Evidência: story: “ver o valor total antes de confirmar”.
- **B02-DEV-002-R04:** Após a confirmação, o assento é reservado e o ingresso é exibido com código QR. Evidência: story: “Após a confirmação, o sistema deve reservar o assento selecionado e exibir o ingresso com um código QR.”.

**Ambiguidades e lacunas esperadas**

- Nenhum issue de requisito anotado.

**Critérios de aceite esperados**

- **B02-DEV-002-C01 — Confirmar compra de assento disponível (EXPLICIT).**
  - Dado: A espectadora está autenticada e o assento selecionado permanece disponível
  - Quando: A espectadora confirma a compra após ver o valor total
  - Então: A compra é confirmada; O assento fica reservado para a sessão; O ingresso com código QR é exibido
  - Evidência: story: “Após a confirmação, o sistema deve reservar o assento selecionado e exibir o ingresso com um código QR.”; confirmed_rule B02-DEV-002-R01: “A compra só pode ser confirmada se o assento selecionado continuar disponível no momento da confirmação.”.
  - Hipóteses: nenhuma registrada.
  - Issues relacionados: nenhum.
- **B02-DEV-002-C02 — Não confirmar assento que ficou indisponível (INFERRED).**
  - Dado: O assento estava disponível quando a compra foi iniciada, mas outra compra o reservou antes da confirmação
  - Quando: A espectadora confirma a compra
  - Então: O sistema revalida a disponibilidade; A compra não é confirmada e não é emitido outro ingresso para o mesmo assento
  - Evidência: confirmed_rule B02-DEV-002-R01: “A compra só pode ser confirmada se o assento selecionado continuar disponível no momento da confirmação.”; confirmed_rule B02-DEV-002-R02: “Cada ingresso fica vinculado a uma sessão, a um assento e a uma pessoa.”.
  - Hipóteses: A mensagem e o estado visual da recusa não estão especificados..
  - Issues relacionados: nenhum.

**Riscos esperados**

- **B02-DEV-002-K01 — TECHNICAL/HIGH.** Duas confirmações concorrentes podem observar o assento como disponível e tentar reservá-lo.
  - Impacto: Mais de uma pessoa pode receber ingresso para o mesmo assento.
  - Justificativa: A disponibilidade é revalidada na confirmação, mas o texto não descreve a atomicidade da reserva concorrente.
  - Mitigação proposta: Tratar a revalidação e a reserva como operação atômica e permitir apenas uma confirmação para o assento.
  - Issues relacionados: nenhum.

**Perguntas esperadas**

- Nenhuma pergunta anotada.

**Scores e justificativas da qualidade do requisito**

| Dimensão | Score | Justificativa |
|---|---:|---|
| CLARITY | 5 | Pessoa, ação, condição do assento e resultado estão definidos. |
| COMPLETENESS | 5 | Disponibilidade na confirmação, reserva e ingresso estão especificados para o objetivo. |
| CONSISTENCY | 5 | História e contexto condicionam a compra à disponibilidade do assento. |
| TESTABILITY | 5 | Disponibilidade na confirmação, reserva e emissão do QR são observáveis. |
| ATOMICITY | 5 | A compra de um ingresso é o objetivo central. |

**Limitações registradas**

- O tratamento visual da falha de confirmação não está definido no texto.

**Leitura crítica: requisito versus gabarito**

- Requisito: O contexto já condicionava a confirmação à disponibilidade no momento da confirmação. O risco de concorrência decorre da disputa técnica pela mesma reserva.
- Gabarito: O gabarito anterior cobria somente sucesso. Agora contém cenário de indisponibilidade na confirmação, sem inventar mensagem de erro.

**Revisão humana individual — reviewer-01**

| Revisora (pseudônimo) | Data | Rubrica | Decisão | Escopo |
|---|---|---|---|---|
| reviewer-01 | 2026-12-06 | 1.0 | aprovada | Esta referência |

**Divergências e adjudicação:** revisão individual; não houve comparação interavaliadoras nem adjudicação. divergence_assessment é not_assessed_single_reviewer; lista vazia de referências não significa divergência resolvida.

Aprovação desta história — reviewer-01: aprovada em 2026-12-06; freeze autorizado.
---

### B02-EVAL-001 — Emprestar e-book disponível

**Partição/categoria:** evaluation / simple.
**Domínio:** biblioteca digital.
**Rubrica/proveniência/status:** 1.0 / ai_assisted_proposal / frozen. Revisora pseudônima reviewer-01; aprovação em 2026-12-06.

**História original**

> Como pessoa leitora autenticada, quero emprestar um e-book disponível por 14 dias, para lê-lo no aplicativo. Se já mantiver 3 empréstimos digitais ativos, o sistema deve impedir um novo empréstimo e informar o limite atingido.

**Contexto original**

> O empréstimo começa no instante da confirmação e termina ao final do 14º dia corrido. A disponibilidade do e-book é verificada novamente no instante da confirmação.

**Regras esperadas**

- **B02-EVAL-001-R01:** O empréstimo começa no instante da confirmação e termina ao final do 14º dia corrido. Evidência: confirmed_rule B02-EVAL-001-R01: “O empréstimo começa no instante da confirmação e termina ao final do 14º dia corrido.”.
- **B02-EVAL-001-R02:** A disponibilidade do e-book é verificada novamente no instante da confirmação. Evidência: confirmed_rule B02-EVAL-001-R02: “A disponibilidade do e-book é verificada novamente no instante da confirmação.”.
- **B02-EVAL-001-R03:** A pessoa leitora deve estar autenticada e solicitar um e-book disponível. Evidência: story: “pessoa leitora autenticada, quero emprestar um e-book disponível”.
- **B02-EVAL-001-R04:** Com 3 empréstimos digitais ativos, um novo empréstimo é impedido e o limite é informado. Evidência: story: “Se já mantiver 3 empréstimos digitais ativos, o sistema deve impedir um novo empréstimo e informar o limite atingido.”.

**Ambiguidades e lacunas esperadas**

- **B02-EVAL-001-I01 — AMBIGUITY/MEDIUM.** A duração é descrita por um instante de início e pelo fim do 14º dia, mas não define a zona/virada de data usada para localizar esse dia.
  - Evidência: story: “por 14 dias”; confirmed_rule B02-EVAL-001-R01: “O empréstimo começa no instante da confirmação e termina ao final do 14º dia corrido.”.
  - Falta: Fuso horário e regra de contagem que relacionam o instante da confirmação ao 14º dia corrido, inclusive o limite exato de expiração.
  - Impacto: Duas implementações podem definir instantes distintos para o encerramento do mesmo empréstimo.
  - Encaminhamento proposto: Confirmar a convenção de contagem e o fuso usados para definir o fim do 14º dia; não trocar automaticamente por 14 × 24 horas.

**Critérios de aceite esperados**

- **B02-EVAL-001-C01 — Emprestar e-book disponível dentro do limite (EXPLICIT).**
  - Dado: A pessoa está autenticada; O e-book está disponível; A pessoa possui menos de 3 empréstimos digitais ativos
  - Quando: A pessoa confirma a solicitação de empréstimo
  - Então: O empréstimo é criado; O prazo termina ao final do 14º dia corrido contado da confirmação
  - Evidência: story: “quero emprestar um e-book disponível por 14 dias”; confirmed_rule B02-EVAL-001-R01: “O empréstimo começa no instante da confirmação e termina ao final do 14º dia corrido.”.
  - Hipóteses: nenhuma registrada.
  - Issues relacionados: nenhum.
- **B02-EVAL-001-C02 — Recusar empréstimo acima do limite ativo (EXPLICIT).**
  - Dado: A pessoa mantém 3 empréstimos digitais ativos
  - Quando: A pessoa solicita outro empréstimo
  - Então: O sistema impede o novo empréstimo; O sistema informa que o limite foi atingido
  - Evidência: story: “Se já mantiver 3 empréstimos digitais ativos, o sistema deve impedir um novo empréstimo e informar o limite atingido.”.
  - Hipóteses: nenhuma registrada.
  - Issues relacionados: nenhum.
- **B02-EVAL-001-C03 — Revalidar disponibilidade ao confirmar (INFERRED).**
  - Dado: O e-book estava disponível quando a pessoa abriu a solicitação; Outra pessoa empresta o e-book antes da confirmação
  - Quando: A primeira pessoa confirma a solicitação
  - Então: O sistema verifica novamente a disponibilidade; O sistema não cria empréstimo se o e-book não estiver mais disponível
  - Evidência: confirmed_rule B02-EVAL-001-R02: “A disponibilidade do e-book é verificada novamente no instante da confirmação.”.
  - Hipóteses: A indisponibilidade após a revalidação impede a criação do empréstimo..
  - Issues relacionados: nenhum.
- **B02-EVAL-001-C04 — Aplicar a convenção confirmada de expiração (SUGGESTED).**
  - Dado: A pessoa confirmou o empréstimo e a convenção de contagem/fuso foi definida
  - Quando: O sistema calcula o término do empréstimo
  - Então: O empréstimo termina no limite definido para o 14º dia corrido segundo a convenção aprovada
  - Evidência: confirmed_rule B02-EVAL-001-R01: “O empréstimo começa no instante da confirmação e termina ao final do 14º dia corrido.”.
  - Hipóteses: A convenção de contagem e o fuso permanecem pendentes; este critério não fixa um instante..
  - Issues relacionados: B02-EVAL-001-I01.

**Riscos esperados**

- **B02-EVAL-001-K01 — TECHNICAL/MEDIUM.** Empréstimos concorrentes podem confirmar o mesmo e-book disponível antes que a primeira confirmação atualize a disponibilidade.
  - Impacto: O sistema pode exceder a disponibilidade ou criar empréstimos inconsistentes.
  - Justificativa: O contexto exige revalidar disponibilidade na confirmação, mas não detalha como duas confirmações simultâneas são serializadas.
  - Mitigação proposta: Revalidar e registrar a reserva/empréstimo em uma operação atômica.
  - Issues relacionados: nenhum.

**Perguntas esperadas**

- **B02-EVAL-001-Q01 (bloqueante sugerida; B02-EVAL-001-I01):** Qual fuso horário e regra de contagem definem o instante final do 14º dia corrido a partir da confirmação?

**Scores e justificativas da qualidade do requisito**

| Dimensão | Score | Justificativa |
|---|---:|---|
| CLARITY | 4 | A duração é clara em termos gerais, mas a fronteira entre instante de início e fim do 14º dia admite ajuste menor. |
| COMPLETENESS | 4 | O prazo existe, mas falta a convenção temporal necessária para determinar o instante final. |
| CONSISTENCY | 5 | Disponibilidade, limite e duração não se contradizem. |
| TESTABILITY | 4 | A duração é testável após fixar fuso e fronteira do 14º dia. |
| ATOMICITY | 5 | A história concentra-se em emprestar um e-book. |

**Limitações registradas**

- O horário/fuso de expiração não foi escolhido; a duração não deve ser convertida em 14 × 24 horas sem decisão.

**Leitura crítica: requisito versus gabarito**

- Requisito: A duração de 14 dias não fixa fuso/instante-limite; a disponibilidade também pode sofrer disputa concorrente.
- Gabarito: A versão anterior não tinha ambiguidade temporal nem risco de empréstimos simultâneos; ambos são acrescentados sem converter o prazo em 14 × 24 horas.

**Revisão humana individual — reviewer-01**

| Revisora (pseudônimo) | Data | Rubrica | Decisão | Escopo |
|---|---|---|---|---|
| reviewer-01 | 2026-12-06 | 1.0 | aprovada | Esta referência |

**Divergências e adjudicação:** revisão individual; não houve comparação interavaliadoras nem adjudicação. divergence_assessment é not_assessed_single_reviewer; lista vazia de referências não significa divergência resolvida.

Aprovação desta história — reviewer-01: aprovada em 2026-12-06; freeze autorizado.
---

### B02-EVAL-002 — Recarregar cartão de transporte

**Partição/categoria:** evaluation / simple.
**Domínio:** recarga de transporte público.
**Rubrica/proveniência/status:** 1.0 / ai_assisted_proposal / frozen. Revisora pseudônima reviewer-01; aprovação em 2026-12-06.

**História original**

> Como pessoa usuária autenticada, quero adicionar um valor entre R$ 10 (inclusive) e R$ 200 (inclusive) ao meu cartão ativo, para usar o transporte público. Antes da confirmação, o sistema deve mostrar o valor da recarga e a taxa. Após a confirmação de um pagamento aprovado, o saldo aumenta exatamente pelo valor da recarga.

**Contexto original**

> Cada recarga é vinculada a um único cartão ativo. Se o pagamento for recusado, o saldo permanece inalterado e a pessoa recebe uma mensagem de recusa. O valor da recarga e a taxa são exibidos em reais com duas casas decimais.

**Regras esperadas**

- **B02-EVAL-002-R01:** Cada recarga é vinculada a um único cartão ativo. Evidência: confirmed_rule B02-EVAL-002-R01: “Cada recarga é vinculada a um único cartão ativo.”.
- **B02-EVAL-002-R02:** Se o pagamento for recusado, o saldo permanece inalterado e a pessoa recebe uma mensagem de recusa. Evidência: confirmed_rule B02-EVAL-002-R02: “Se o pagamento for recusado, o saldo permanece inalterado e a pessoa recebe uma mensagem de recusa.”.
- **B02-EVAL-002-R03:** O valor da recarga e a taxa são exibidos em reais com duas casas decimais. Evidência: confirmed_rule B02-EVAL-002-R03: “O valor da recarga e a taxa são exibidos em reais com duas casas decimais.”.
- **B02-EVAL-002-R04:** O valor de recarga permitido está entre R$ 10 e R$ 200, inclusive. Evidência: story: “entre R$ 10 (inclusive) e R$ 200 (inclusive)”.
- **B02-EVAL-002-R05:** Valor da recarga e taxa devem aparecer antes da confirmação. Evidência: story: “Antes da confirmação, o sistema deve mostrar o valor da recarga e a taxa.”.
- **B02-EVAL-002-R06:** Após pagamento aprovado, o saldo aumenta exatamente pelo valor da recarga. Evidência: story: “Após a confirmação de um pagamento aprovado, o saldo aumenta exatamente pelo valor da recarga.”.

**Ambiguidades e lacunas esperadas**

- **B02-EVAL-002-I01 — OMISSION/MEDIUM.** O texto exige mostrar uma taxa, mas não determina como seu valor é calculado ou obtido.
  - Evidência: story: “mostrar o valor da recarga e a taxa”.
  - Falta: Regra ou fonte de cálculo da taxa exibida para a recarga.
  - Impacto: Sem regra ou fonte do valor, não se pode confirmar que a taxa apresentada está correta.
  - Encaminhamento proposto: Definir a fórmula ou a fonte autoritativa da taxa antes de validar seu valor.

**Critérios de aceite esperados**

- **B02-EVAL-002-C01 — Exibir dados da recarga antes da confirmação (EXPLICIT).**
  - Dado: A pessoa está autenticada, possui cartão ativo e informou valor dentro da faixa permitida
  - Quando: A pessoa consulta a recarga antes de confirmar
  - Então: Valor da recarga e taxa são exibidos em reais com duas casas decimais; A pessoa pode confirmar após visualizar os valores
  - Evidência: story: “Antes da confirmação, o sistema deve mostrar o valor da recarga e a taxa.”; confirmed_rule B02-EVAL-002-R03: “O valor da recarga e a taxa são exibidos em reais com duas casas decimais.”.
  - Hipóteses: O cálculo ou a fonte da taxa não foram informados..
  - Issues relacionados: B02-EVAL-002-I01.
- **B02-EVAL-002-C02 — Atualizar saldo após pagamento aprovado (EXPLICIT).**
  - Dado: O cartão permanece ativo e o pagamento é aprovado
  - Quando: A recarga é confirmada
  - Então: O saldo aumenta exatamente pelo valor da recarga
  - Evidência: story: “o saldo aumenta exatamente pelo valor da recarga”.
  - Hipóteses: nenhuma registrada.
  - Issues relacionados: nenhum.
- **B02-EVAL-002-C03 — Manter saldo após pagamento recusado (EXPLICIT).**
  - Dado: O pagamento da recarga é recusado
  - Quando: O sistema recebe a recusa
  - Então: O saldo permanece inalterado; A pessoa recebe uma mensagem de recusa
  - Evidência: confirmed_rule B02-EVAL-002-R02: “Se o pagamento for recusado, o saldo permanece inalterado e a pessoa recebe uma mensagem de recusa.”.
  - Hipóteses: nenhuma registrada.
  - Issues relacionados: nenhum.
- **B02-EVAL-002-C04 — Aceitar o valor mínimo inclusivo (EXPLICIT).**
  - Dado: A pessoa autenticada possui cartão ativo e informa exatamente R$ 10
  - Quando: A pessoa solicita a recarga
  - Então: O valor atende ao limite mínimo e pode seguir para confirmação
  - Evidência: story: “R$ 10 (inclusive)”.
  - Hipóteses: nenhuma registrada.
  - Issues relacionados: nenhum.
- **B02-EVAL-002-C05 — Aceitar o valor máximo inclusivo (EXPLICIT).**
  - Dado: A pessoa autenticada possui cartão ativo e informa exatamente R$ 200
  - Quando: A pessoa solicita a recarga
  - Então: O valor atende ao limite máximo e pode seguir para confirmação
  - Evidência: story: “R$ 200 (inclusive)”.
  - Hipóteses: nenhuma registrada.
  - Issues relacionados: nenhum.
- **B02-EVAL-002-C06 — Não aceitar valor abaixo do mínimo (INFERRED).**
  - Dado: A pessoa informa valor inferior a R$ 10
  - Quando: A pessoa solicita a recarga
  - Então: A recarga não é aceita
  - Evidência: story: “entre R$ 10 (inclusive) e R$ 200 (inclusive)”.
  - Hipóteses: O texto não define mensagem nem formato de erro..
  - Issues relacionados: nenhum.
- **B02-EVAL-002-C07 — Não aceitar valor acima do máximo (INFERRED).**
  - Dado: A pessoa informa valor superior a R$ 200
  - Quando: A pessoa solicita a recarga
  - Então: A recarga não é aceita
  - Evidência: story: “entre R$ 10 (inclusive) e R$ 200 (inclusive)”.
  - Hipóteses: O texto não define mensagem nem formato de erro..
  - Issues relacionados: nenhum.

**Riscos esperados**

- **B02-EVAL-002-K01 — FINANCIAL/MEDIUM.** Repetição da confirmação ou de uma solicitação após resposta incerta pode creditar a mesma recarga mais de uma vez.
  - Impacto: O saldo pode ser aumentado em duplicidade e gerar perda financeira ou reconciliação manual.
  - Justificativa: A história especifica o resultado da confirmação, mas não declara uma regra de idempotência para solicitações repetidas.
  - Mitigação proposta: Detectar duplicidade da mesma operação antes de creditar saldo e manter trilha da confirmação.
  - Issues relacionados: nenhum.

**Perguntas esperadas**

- **B02-EVAL-002-Q01 (bloqueante sugerida; B02-EVAL-002-I01):** Qual fórmula ou fonte autoritativa determina a taxa da recarga?

**Scores e justificativas da qualidade do requisito**

| Dimensão | Score | Justificativa |
|---|---:|---|
| CLARITY | 5 | Faixa, moeda e resultados estão descritos em termos claros. |
| COMPLETENESS | 4 | O fluxo está descrito, mas a regra/fonte da taxa exibida é uma lacuna secundária. |
| CONSISTENCY | 5 | Resultados de pagamento aprovado e recusado não se contradizem. |
| TESTABILITY | 4 | Limites e saldo são testáveis; a correção do valor da taxa depende de sua fórmula/fonte. |
| ATOMICITY | 5 | A história cobre uma operação de recarga. |

**Limitações registradas**

- A fórmula/fonte da taxa e a mensagem para valores inválidos não estão especificadas.

**Leitura crítica: requisito versus gabarito**

- Requisito: A fórmula/fonte da taxa não aparece. A faixa numérica é explícita; mensagens de erro permanecem não especificadas.
- Gabarito: C02 antes citava regra de cartão ativo como evidência do aumento exato. A evidência agora é o trecho da história. Foram adicionados limites inclusivos, fora da faixa e risco de duplicidade.

**Revisão humana individual — reviewer-01**

| Revisora (pseudônimo) | Data | Rubrica | Decisão | Escopo |
|---|---|---|---|---|
| reviewer-01 | 2026-12-06 | 1.0 | aprovada | Esta referência |

**Divergências e adjudicação:** revisão individual; não houve comparação interavaliadoras nem adjudicação. divergence_assessment é not_assessed_single_reviewer; lista vazia de referências não significa divergência resolvida.

Aprovação desta história — reviewer-01: aprovada em 2026-12-06; freeze autorizado.
---

### B02-EVAL-003 — Matricular-se em disciplina com turma concorrida

**Partição/categoria:** evaluation / complex.
**Domínio:** matrícula universitária.
**Rubrica/proveniência/status:** 1.0 / ai_assisted_proposal / frozen. Revisora pseudônima reviewer-01; aprovação em 2026-12-06.

**História original**

> Como estudante com matrícula ativa, quero solicitar matrícula em uma turma, para cursar uma disciplina neste semestre.

**Contexto original**

> As solicitações são aceitas entre 1 e 15 de março de 2027, inclusive, no horário de Brasília. A pessoa deve ter concluído os pré-requisitos com nota final igual ou superior a 6,0. Cada pessoa pode ter no máximo quatro matrículas confirmadas no semestre e apenas uma matrícula ativa por disciplina; estar na lista de espera também conta como matrícula ativa nessa disciplina. Se houver vaga, a matrícula é confirmada imediatamente. Se a turma estiver cheia, a pessoa pode entrar em uma lista de espera de até 10 posições; se a lista também estiver cheia, a solicitação é recusada com essa informação. A lista é ordenada pelo instante de entrada. Quando surge uma vaga, a primeira pessoa recebe uma oferta e tem 24 horas corridas a partir do envio para aceitá-la. Se o prazo expirar, a oferta é cancelada e enviada à próxima pessoa da lista.

**Regras esperadas**

- **B02-EVAL-003-R01:** As solicitações são aceitas entre 1 e 15 de março de 2027, inclusive, no horário de Brasília. Evidência: confirmed_rule B02-EVAL-003-R01: “As solicitações são aceitas entre 1 e 15 de março de 2027, inclusive, no horário de Brasília.”.
- **B02-EVAL-003-R02:** A pessoa deve ter concluído os pré-requisitos com nota final igual ou superior a 6,0. Evidência: confirmed_rule B02-EVAL-003-R02: “A pessoa deve ter concluído os pré-requisitos com nota final igual ou superior a 6,0.”.
- **B02-EVAL-003-R03:** Cada pessoa pode ter no máximo quatro matrículas confirmadas no semestre e apenas uma matrícula ativa por disciplina; estar na lista de espera também conta como matrícula ativa nessa disciplina. Evidência: confirmed_rule B02-EVAL-003-R03: “Cada pessoa pode ter no máximo quatro matrículas confirmadas no semestre e apenas uma matrícula ativa por disciplina; estar na lista de espera também conta como matrícula ativa nessa disciplina.”.
- **B02-EVAL-003-R04:** Se houver vaga, a matrícula é confirmada imediatamente. Se a turma estiver cheia, a pessoa pode entrar em uma lista de espera de até 10 posições; se a lista também estiver cheia, a solicitação é recusada com essa informação. Evidência: confirmed_rule B02-EVAL-003-R04: “Se houver vaga, a matrícula é confirmada imediatamente. Se a turma estiver cheia, a pessoa pode entrar em uma lista de espera de até 10 posições; se a lista também estiver cheia, a solicitação é recusada com essa informação.”.
- **B02-EVAL-003-R05:** A lista é ordenada pelo instante de entrada. Quando surge uma vaga, a primeira pessoa recebe uma oferta e tem 24 horas corridas a partir do envio para aceitá-la. Se o prazo expirar, a oferta é cancelada e enviada à próxima pessoa da lista. Evidência: confirmed_rule B02-EVAL-003-R05: “A lista é ordenada pelo instante de entrada. Quando surge uma vaga, a primeira pessoa recebe uma oferta e tem 24 horas corridas a partir do envio para aceitá-la. Se o prazo expirar, a oferta é cancelada e enviada à próxima pessoa da lista.”.
- **B02-EVAL-003-R06:** A pessoa com matrícula ativa solicita vaga em uma turma para cursar a disciplina no semestre. Evidência: story: “Como estudante com matrícula ativa, quero solicitar matrícula em uma turma, para cursar uma disciplina neste semestre.”.

**Ambiguidades e lacunas esperadas**

- **B02-EVAL-003-I01 — OMISSION/MEDIUM.** A regra especifica oferta e expiração, mas não diz se aceitar confirma a matrícula ou qual resultado é registrado.
  - Evidência: confirmed_rule B02-EVAL-003-R05: “tem 24 horas corridas a partir do envio para aceitá-la”.
  - Falta: Resultado da matrícula quando a pessoa aceita a oferta dentro das 24 horas.
  - Impacto: A pessoa e a instituição podem interpretar de forma diferente o estado após a aceitação.
  - Encaminhamento proposto: Definir o efeito da aceitação e o estado final da matrícula.
- **B02-EVAL-003-I02 — OMISSION/MEDIUM.** A regra não define reserva/concorrência da vaga durante a janela de 24 horas.
  - Evidência: confirmed_rule B02-EVAL-003-R05: “Quando surge uma vaga, a primeira pessoa recebe uma oferta”.
  - Falta: Se e por quanto tempo a vaga fica reservada enquanto a oferta está válida.
  - Impacto: A mesma vaga pode ser oferecida ou atribuída a mais de uma pessoa.
  - Encaminhamento proposto: Definir reserva da vaga, expiração e liberação antes de ofertar à próxima pessoa.
- **B02-EVAL-003-I03 — OMISSION/MEDIUM.** As regras definem elegibilidade ao solicitar, mas não dizem se as condições são verificadas novamente após a espera.
  - Evidência: confirmed_rule B02-EVAL-003-R02: “A pessoa deve ter concluído os pré-requisitos com nota final igual ou superior a 6,0.”; confirmed_rule B02-EVAL-003-R03: “Cada pessoa pode ter no máximo quatro matrículas confirmadas no semestre e apenas uma matrícula ativa por disciplina; estar na lista de espera também conta como matrícula ativa nessa disciplina.”.
  - Falta: Se elegibilidade, limite semestral e duplicidade da disciplina são revalidados quando a oferta é aceita.
  - Impacto: Mudanças de matrícula ou elegibilidade durante a espera podem produzir confirmação indevida.
  - Encaminhamento proposto: Definir quais condições são revalidadas no aceite e como uma pessoa inelegível libera a vaga.

**Critérios de aceite esperados**

- **B02-EVAL-003-C01 — Confirmar matrícula elegível em turma com vaga (EXPLICIT).**
  - Dado: Pessoa tem matrícula ativa, está no período, atende aos pré-requisitos, tem menos de quatro matrículas confirmadas e não tem matrícula ativa na disciplina
  - Quando: Solicita matrícula em turma com vaga
  - Então: A matrícula é confirmada imediatamente
  - Evidência: confirmed_rule B02-EVAL-003-R01: “As solicitações são aceitas entre 1 e 15 de março de 2027, inclusive, no horário de Brasília.”; confirmed_rule B02-EVAL-003-R02: “A pessoa deve ter concluído os pré-requisitos com nota final igual ou superior a 6,0.”; confirmed_rule B02-EVAL-003-R03: “Cada pessoa pode ter no máximo quatro matrículas confirmadas no semestre e apenas uma matrícula ativa por disciplina; estar na lista de espera também conta como matrícula ativa nessa disciplina.”; confirmed_rule B02-EVAL-003-R04: “Se houver vaga, a matrícula é confirmada imediatamente.”.
  - Hipóteses: nenhuma registrada.
  - Issues relacionados: nenhum.
- **B02-EVAL-003-C02 — Entrar no fim da lista de espera (EXPLICIT).**
  - Dado: Turma cheia, lista com menos de 10 posições e pessoa sem matrícula ativa na disciplina
  - Quando: Pessoa elegível solicita matrícula no período
  - Então: Pessoa é adicionada ao fim da lista ordenada por instante de entrada
  - Evidência: confirmed_rule B02-EVAL-003-R04: “a pessoa pode entrar em uma lista de espera de até 10 posições”; confirmed_rule B02-EVAL-003-R05: “A lista é ordenada pelo instante de entrada.”.
  - Hipóteses: nenhuma registrada.
  - Issues relacionados: nenhum.
- **B02-EVAL-003-C03 — Ofertar vaga e encaminhar após expiração (EXPLICIT).**
  - Dado: Há vaga e pessoa na lista de espera
  - Quando: A vaga fica disponível
  - Então: Oferta é enviada à primeira pessoa da lista; A pessoa tem 24 horas corridas para aceitar; Se expirar, oferta é cancelada e encaminhada à próxima
  - Evidência: confirmed_rule B02-EVAL-003-R05: “A lista é ordenada pelo instante de entrada. Quando surge uma vaga, a primeira pessoa recebe uma oferta e tem 24 horas corridas a partir do envio para aceitá-la. Se o prazo expirar, a oferta é cancelada e enviada à próxima pessoa da lista.”.
  - Hipóteses: nenhuma registrada.
  - Issues relacionados: B02-EVAL-003-I01, B02-EVAL-003-I02, B02-EVAL-003-I03.
- **B02-EVAL-003-C04 — Recusar quando a lista está cheia (EXPLICIT).**
  - Dado: Turma cheia e lista com 10 posições ocupadas
  - Quando: Pessoa solicita matrícula
  - Então: Solicitação é recusada com informação de lista cheia
  - Evidência: confirmed_rule B02-EVAL-003-R04: “se a lista também estiver cheia, a solicitação é recusada com essa informação.”.
  - Hipóteses: nenhuma registrada.
  - Issues relacionados: nenhum.
- **B02-EVAL-003-C05 — Recusar solicitação fora do período (INFERRED).**
  - Dado: Data está antes de 1 ou depois de 15 de março de 2027 no horário de Brasília
  - Quando: Pessoa solicita matrícula
  - Então: Solicitação não é aceita
  - Evidência: confirmed_rule B02-EVAL-003-R01: “As solicitações são aceitas entre 1 e 15 de março de 2027, inclusive, no horário de Brasília.”.
  - Hipóteses: A mensagem de recusa não está definida..
  - Issues relacionados: nenhum.
- **B02-EVAL-003-C06 — Recusar pessoa sem pré-requisito (INFERRED).**
  - Dado: Pessoa não concluiu um pré-requisito ou obteve nota final inferior a 6,0
  - Quando: Pessoa solicita matrícula
  - Então: Matrícula não é confirmada nem incluída na lista de espera
  - Evidência: confirmed_rule B02-EVAL-003-R02: “A pessoa deve ter concluído os pré-requisitos com nota final igual ou superior a 6,0.”.
  - Hipóteses: A mensagem e o estado da solicitação inelegível não estão definidos..
  - Issues relacionados: nenhum.
- **B02-EVAL-003-C07 — Respeitar o máximo de quatro matrículas (INFERRED).**
  - Dado: Pessoa já tem quatro matrículas confirmadas no semestre
  - Quando: Solicita uma quinta matrícula
  - Então: Nova matrícula não é confirmada
  - Evidência: confirmed_rule B02-EVAL-003-R03: “no máximo quatro matrículas confirmadas no semestre”.
  - Hipóteses: A mensagem de recusa não está definida..
  - Issues relacionados: nenhum.
- **B02-EVAL-003-C08 — Impedir matrícula duplicada na disciplina (EXPLICIT).**
  - Dado: Pessoa já tem matrícula ativa ou está na lista de espera para a disciplina
  - Quando: Solicita novamente a mesma disciplina
  - Então: Uma segunda matrícula ativa na disciplina não é criada
  - Evidência: confirmed_rule B02-EVAL-003-R03: “estar na lista de espera também conta como matrícula ativa nessa disciplina”.
  - Hipóteses: nenhuma registrada.
  - Issues relacionados: nenhum.

**Riscos esperados**

- **B02-EVAL-003-K01 — TECHNICAL/HIGH.** Processamento concorrente da vaga pode emitir ofertas duplicadas ou alterar a ordem da lista.
  - Impacto: Pessoas podem receber decisões inconsistentes sobre matrícula e prioridade.
  - Justificativa: A fila ordenada e o controle de uma vaga ao longo de uma oferta dependem de reserva e transições concorrentes.
  - Mitigação proposta: Atribuir/reservar a vaga atomicamente e manter a ordem antes de enviar notificações.
  - Issues relacionados: B02-EVAL-003-I02.

**Perguntas esperadas**

- **B02-EVAL-003-Q01 (bloqueante sugerida; B02-EVAL-003-I01):** O que ocorre quando a pessoa aceita a oferta dentro das 24 horas: a matrícula é confirmada e qual estado fica registrado?
- **B02-EVAL-003-Q02 (bloqueante sugerida; B02-EVAL-003-I02):** A vaga fica reservada durante as 24 horas da oferta? Quando ela é liberada para a próxima pessoa?
- **B02-EVAL-003-Q03 (bloqueante sugerida; B02-EVAL-003-I03):** Quais condições de elegibilidade são revalidadas quando a pessoa aceita a oferta?

**Scores e justificativas da qualidade do requisito**

| Dimensão | Score | Justificativa |
|---|---:|---|
| CLARITY | 5 | Datas, notas, limites e estados principais têm valores explícitos. |
| COMPLETENESS | 2 | O resultado da aceitação da oferta e a reserva/revalidação da vaga são condições centrais não definidas. |
| CONSISTENCY | 5 | As regras de período, elegibilidade, capacidade e fila não se contradizem. |
| TESTABILITY | 3 | A elegibilidade inicial é verificável, mas o estado após aceite e o ciclo de reserva não são. |
| ATOMICITY | 5 | Os detalhes pertencem ao único objetivo de solicitar matrícula em uma disciplina. |

**Limitações registradas**

- Efeito do aceite, reserva temporária da vaga e revalidação de elegibilidade permanecem pendentes; não são presumidos.

**Leitura crítica: requisito versus gabarito**

- Requisito: Faltavam resultados definidos para aceitar oferta, reservar a vaga durante a janela e revalidar elegibilidade.
- Gabarito: O gabarito agora cobre rejeições de elegibilidade, período, limite e duplicidade. As três lacunas do ciclo de oferta são issues explícitos, sem resultado inventado.

**Revisão humana individual — reviewer-01**

| Revisora (pseudônimo) | Data | Rubrica | Decisão | Escopo |
|---|---|---|---|---|
| reviewer-01 | 2026-12-06 | 1.0 | aprovada | Esta referência |

**Divergências e adjudicação:** revisão individual; não houve comparação interavaliadoras nem adjudicação. divergence_assessment é not_assessed_single_reviewer; lista vazia de referências não significa divergência resolvida.

Aprovação desta história — reviewer-01: aprovada em 2026-12-06; freeze autorizado.
---

### B02-EVAL-004 — Enviar despesa profissional para reembolso

**Partição/categoria:** evaluation / complex.
**Domínio:** reembolso de despesas corporativas.
**Rubrica/proveniência/status:** 1.0 / ai_assisted_proposal / frozen. Revisora pseudônima reviewer-01; aprovação em 2026-12-06.

**História original**

> Como colaboradora, quero enviar uma despesa profissional para solicitar reembolso e acompanhar a decisão.

**Contexto original**

> Cada item deve informar valor em reais, data da compra e categoria, e incluir nota fiscal detalhada emitida para a empresa. A solicitação pode ser enviada até 30 dias corridos após a compra. Despesas pessoais não são reembolsáveis. Despesas inferiores a R$ 500 exigem aprovação da liderança direta; despesas de R$ 500 ou mais exigem primeiro a aprovação da liderança direta e depois a aprovação do financeiro. O prazo de decisão é de até cinco dias úteis depois que todos os documentos obrigatórios forem enviados. Uma rejeição deve apresentar o motivo, e a pessoa pode reenviar o item corrigido uma única vez em até 10 dias corridos. Uma nota fiscal com o mesmo número e CNPJ não pode ser reembolsada mais de uma vez.

**Regras esperadas**

- **B02-EVAL-004-R01:** Cada item deve informar valor em reais, data da compra e categoria, e incluir nota fiscal detalhada emitida para a empresa. Evidência: confirmed_rule B02-EVAL-004-R01: “Cada item deve informar valor em reais, data da compra e categoria, e incluir nota fiscal detalhada emitida para a empresa.”.
- **B02-EVAL-004-R02:** A solicitação pode ser enviada até 30 dias corridos após a compra. Evidência: confirmed_rule B02-EVAL-004-R02: “A solicitação pode ser enviada até 30 dias corridos após a compra.”.
- **B02-EVAL-004-R03:** Despesas pessoais não são reembolsáveis. Evidência: confirmed_rule B02-EVAL-004-R03: “Despesas pessoais não são reembolsáveis.”.
- **B02-EVAL-004-R04:** Despesas inferiores a R$ 500 exigem aprovação da liderança direta; despesas de R$ 500 ou mais exigem primeiro a aprovação da liderança direta e depois a aprovação do financeiro. Evidência: confirmed_rule B02-EVAL-004-R04: “Despesas inferiores a R$ 500 exigem aprovação da liderança direta; despesas de R$ 500 ou mais exigem primeiro a aprovação da liderança direta e depois a aprovação do financeiro.”.
- **B02-EVAL-004-R05:** O prazo de decisão é de até cinco dias úteis depois que todos os documentos obrigatórios forem enviados. Evidência: confirmed_rule B02-EVAL-004-R05: “O prazo de decisão é de até cinco dias úteis depois que todos os documentos obrigatórios forem enviados.”.
- **B02-EVAL-004-R06:** Uma rejeição deve apresentar o motivo, e a pessoa pode reenviar o item corrigido uma única vez em até 10 dias corridos. Evidência: confirmed_rule B02-EVAL-004-R06: “Uma rejeição deve apresentar o motivo, e a pessoa pode reenviar o item corrigido uma única vez em até 10 dias corridos.”.
- **B02-EVAL-004-R07:** Uma nota fiscal com o mesmo número e CNPJ não pode ser reembolsada mais de uma vez. Evidência: confirmed_rule B02-EVAL-004-R07: “Uma nota fiscal com o mesmo número e CNPJ não pode ser reembolsada mais de uma vez.”.
- **B02-EVAL-004-R08:** A colaboradora quer acompanhar a decisão sobre o pedido de reembolso. Evidência: story: “acompanhar a decisão”.

**Ambiguidades e lacunas esperadas**

- **B02-EVAL-004-I01 — VAGUENESS/MEDIUM.** As durações estão descritas, mas faltam convenções temporais necessárias para decidir casos na fronteira.
  - Evidência: confirmed_rule B02-EVAL-004-R02: “até 30 dias corridos após a compra.”; confirmed_rule B02-EVAL-004-R05: “até cinco dias úteis depois que todos os documentos obrigatórios forem enviados.”; confirmed_rule B02-EVAL-004-R06: “em até 10 dias corridos.”.
  - Falta: Calendário de dias úteis, fuso/instante-limite e marco exato para iniciar/encerrar os prazos de 30, 5 e 10 dias.
  - Impacto: Envios no último dia, feriados e início do prazo após rejeição ou documentação completa podem receber tratamento diferente.
  - Encaminhamento proposto: Definir calendário, fuso, inclusividade e evento que inicia cada prazo.
- **B02-EVAL-004-I02 — VAGUENESS/MEDIUM.** Acompanhar a decisão não define o nível de detalhe ou a atualização visível do processo.
  - Evidência: story: “acompanhar a decisão”.
  - Falta: Quais estados da solicitação e qual decisão ficam disponíveis à colaboradora, e em que momento.
  - Impacto: A colaboradora pode não saber se o item foi recebido, está pendente, foi aprovado ou foi rejeitado.
  - Encaminhamento proposto: Definir estados consultáveis e como o resultado da aprovação/rejeição é apresentado.

**Critérios de aceite esperados**

- **B02-EVAL-004-C01 — Enviar despesa profissional com documentação (EXPLICIT).**
  - Dado: Despesa é profissional, enviada dentro de 30 dias e contém valor, data, categoria e nota detalhada para a empresa
  - Quando: Colaboradora envia a solicitação
  - Então: Item completo fica disponível para análise; Despesa pessoal ou sem documentos obrigatórios não é elegível
  - Evidência: confirmed_rule B02-EVAL-004-R01: “Cada item deve informar valor em reais, data da compra e categoria, e incluir nota fiscal detalhada emitida para a empresa.”; confirmed_rule B02-EVAL-004-R02: “A solicitação pode ser enviada até 30 dias corridos após a compra.”; confirmed_rule B02-EVAL-004-R03: “Despesas pessoais não são reembolsáveis.”.
  - Hipóteses: nenhuma registrada.
  - Issues relacionados: nenhum.
- **B02-EVAL-004-C02 — Encaminhar despesa abaixo de R$ 500 à liderança (EXPLICIT).**
  - Dado: Despesa elegível tem valor inferior a R$ 500
  - Quando: O item é encaminhado para aprovação
  - Então: A solicitação é encaminhada à liderança direta; aprovação ainda depende da decisão dessa pessoa
  - Evidência: confirmed_rule B02-EVAL-004-R04: “Despesas inferiores a R$ 500 exigem aprovação da liderança direta”.
  - Hipóteses: nenhuma registrada.
  - Issues relacionados: nenhum.
- **B02-EVAL-004-C03 — Encaminhar despesa de R$ 500 ou mais em sequência (EXPLICIT).**
  - Dado: Despesa elegível tem valor de R$ 500 ou mais
  - Quando: O item é encaminhado para aprovação
  - Então: A solicitação vai primeiro à liderança direta; Somente após aprovação da liderança segue ao financeiro
  - Evidência: confirmed_rule B02-EVAL-004-R04: “despesas de R$ 500 ou mais exigem primeiro a aprovação da liderança direta e depois a aprovação do financeiro.”.
  - Hipóteses: A regra exige aprovações; não garante que os responsáveis aprovarão..
  - Issues relacionados: nenhum.
- **B02-EVAL-004-C04 — Apresentar motivo e limitar reenvio após rejeição (EXPLICIT).**
  - Dado: Despesa foi rejeitada
  - Quando: A decisão de rejeição é registrada
  - Então: Motivo da rejeição é apresentado; Um item corrigido pode ser reenviado uma única vez em até 10 dias corridos após a rejeição; a fronteira exata de contagem continua pendente
  - Evidência: confirmed_rule B02-EVAL-004-R06: “Uma rejeição deve apresentar o motivo, e a pessoa pode reenviar o item corrigido uma única vez em até 10 dias corridos.”.
  - Hipóteses: O início exato e o limite horário dos 10 dias precisam de definição..
  - Issues relacionados: B02-EVAL-004-I01.
- **B02-EVAL-004-C05 — Impedir reembolso duplicado por nota e CNPJ (EXPLICIT).**
  - Dado: Já existe reembolso com o mesmo número de nota e CNPJ
  - Quando: Colaboradora envia a nota novamente
  - Então: O segundo reembolso não é realizado
  - Evidência: confirmed_rule B02-EVAL-004-R07: “Uma nota fiscal com o mesmo número e CNPJ não pode ser reembolsada mais de uma vez.”.
  - Hipóteses: nenhuma registrada.
  - Issues relacionados: nenhum.
- **B02-EVAL-004-C06 — Permitir acompanhar o estado e a decisão (INFERRED).**
  - Dado: Solicitação foi enviada
  - Quando: A colaboradora consulta o pedido
  - Então: O estado atual e a decisão disponível podem ser consultados
  - Evidência: story: “acompanhar a decisão”.
  - Hipóteses: Estados, frequência de atualização e canal de consulta não estão definidos..
  - Issues relacionados: B02-EVAL-004-I02.
- **B02-EVAL-004-C07 — Cumprir prazo de decisão após documentação completa (EXPLICIT).**
  - Dado: Todos os documentos obrigatórios foram enviados
  - Quando: Inicia a contagem do prazo de análise
  - Então: A decisão é tomada em até cinco dias úteis segundo o calendário e fronteira aprovados
  - Evidência: confirmed_rule B02-EVAL-004-R05: “O prazo de decisão é de até cinco dias úteis depois que todos os documentos obrigatórios forem enviados.”.
  - Hipóteses: Calendário, fuso e instante limite devem ser definidos..
  - Issues relacionados: B02-EVAL-004-I01.
- **B02-EVAL-004-C08 — Não reembolsar despesa pessoal (EXPLICIT).**
  - Dado: A despesa é pessoal
  - Quando: O pedido é analisado
  - Então: A despesa não é elegível para reembolso
  - Evidência: confirmed_rule B02-EVAL-004-R03: “Despesas pessoais não são reembolsáveis.”.
  - Hipóteses: nenhuma registrada.
  - Issues relacionados: nenhum.

**Riscos esperados**

- **B02-EVAL-004-K01 — FINANCIAL/MEDIUM.** Aplicar incorretamente o limite de R$ 500 ou a ordem de aprovação pode resultar em reembolso indevido.
  - Impacto: A empresa pode pagar uma despesa sem as aprovações exigidas ou atrasar um pagamento devido.
  - Justificativa: Há rotas distintas abaixo e a partir de R$ 500, e a rota maior é sequencial.
  - Mitigação proposta: Testar valores imediatamente abaixo, iguais e acima de R$ 500 e verificar o encaminhamento, sem assumir aprovação automática.
  - Issues relacionados: nenhum.
- **B02-EVAL-004-K02 — FINANCIAL/MEDIUM.** Envios repetidos da mesma nota podem gerar tentativa de reembolso duplicado.
  - Impacto: A empresa pode pagar duas vezes a mesma despesa.
  - Justificativa: O gabarito exige unicidade por número da nota e CNPJ, mas a execução concorrente ainda é risco operacional.
  - Mitigação proposta: Verificar unicidade de forma atômica para a combinação número da nota e CNPJ.
  - Issues relacionados: nenhum.

**Perguntas esperadas**

- **B02-EVAL-004-Q01 (bloqueante sugerida; B02-EVAL-004-I01):** Qual calendário, fuso e fronteira de horário definem os prazos de 30, 5 e 10 dias?
- **B02-EVAL-004-Q02 (bloqueante sugerida; B02-EVAL-004-I01):** Os 10 dias para reenviar começam na data da rejeição e incluem o último dia até qual horário?
- **B02-EVAL-004-Q03 (não bloqueante sugerida; B02-EVAL-004-I02):** Quais estados e resultados da solicitação a colaboradora consegue acompanhar?

**Scores e justificativas da qualidade do requisito**

| Dimensão | Score | Justificativa |
|---|---:|---|
| CLARITY | 3 | A maior parte das regras é objetiva, mas acompanhar e algumas fronteiras temporais admitem interpretações. |
| COMPLETENESS | 3 | Há condições de elegibilidade e aprovação, mas estados consultáveis e convenções temporais ainda faltam. |
| CONSISTENCY | 5 | Faixas abaixo e a partir de R$ 500 são compatíveis e não se sobrepõem. |
| TESTABILITY | 3 | Valores e etapas são verificáveis, mas os limites exatos dos prazos e o acompanhamento não são. |
| ATOMICITY | 4 | Envio, aprovação, rejeição e correção são etapas do mesmo fluxo, embora possam ser divididas em histórias menores. |

**Limitações registradas**

- Calendário/fuso dos prazos e estados de acompanhamento não estão definidos.
- Aprovação exigida não significa aprovação garantida.

**Leitura crítica: requisito versus gabarito**

- Requisito: Os prazos precisam de calendário/fuso/fronteira; acompanhar decisão não define estados consultáveis.
- Gabarito: O gabarito anterior dizia que a liderança/financeiro aprovava, confundindo aprovação exigida com garantida, e não cobria acompanhamento. Agora descreve encaminhamento, decisão pendente, rejeição/reenvio, prazo e duplicidade.

**Revisão humana individual — reviewer-01**

| Revisora (pseudônimo) | Data | Rubrica | Decisão | Escopo |
|---|---|---|---|---|
| reviewer-01 | 2026-12-06 | 1.0 | aprovada | Esta referência |

**Divergências e adjudicação:** revisão individual; não houve comparação interavaliadoras nem adjudicação. divergence_assessment é not_assessed_single_reviewer; lista vazia de referências não significa divergência resolvida.

Aprovação desta história — reviewer-01: aprovada em 2026-12-06; freeze autorizado.
---

### B02-EVAL-005 — Pedir folga com aprovação rápida

**Partição/categoria:** evaluation / problematic.
**Domínio:** gestão de ausências de pessoas.
**Rubrica/proveniência/status:** 1.0 / ai_assisted_proposal / frozen. Revisora pseudônima reviewer-01; aprovação em 2026-12-06.

**História original**

> Como integrante da equipe, quero pedir folga quando precisar e receber a decisão rapidamente, para conseguir me organizar.

**Contexto original**

> O pedido deve ser aprovado por um gestor. O saldo de dias disponível aparece na tela do pedido.

**Regras esperadas**

- **B02-EVAL-005-R01:** O pedido deve ser aprovado por um gestor. Evidência: confirmed_rule B02-EVAL-005-R01: “O pedido deve ser aprovado por um gestor.”.
- **B02-EVAL-005-R02:** O saldo de dias disponível aparece na tela do pedido. Evidência: confirmed_rule B02-EVAL-005-R02: “O saldo de dias disponível aparece na tela do pedido.”.
- **B02-EVAL-005-R03:** A integrante quer solicitar folga quando precisar e receber uma decisão sem demora definida. Evidência: story: “pedir folga quando precisar e receber a decisão rapidamente”.

**Ambiguidades e lacunas esperadas**

- **B02-EVAL-005-I01 — AMBIGUITY/MEDIUM.** Folga pode representar categorias de ausência com regras distintas.
  - Evidência: story: “folga”.
  - Falta: Tipo de ausência e unidade de solicitação a que folga se refere.
  - Impacto: A equipe pode implementar fluxo e cálculo de saldo para modalidades diferentes.
  - Encaminhamento proposto: Indicar quais modalidades de ausência estão incluídas nesta história.
- **B02-EVAL-005-I02 — VAGUENESS/MEDIUM.** Rapidamente não estabelece um prazo verificável para a aprovação.
  - Evidência: story: “rapidamente”.
  - Falta: Prazo de decisão e definição de dias úteis ou corridos.
  - Impacto: Não é possível medir atendimento nem avisar a pessoa sobre atrasos.
  - Encaminhamento proposto: Definir o prazo de decisão e como ele será contado.
- **B02-EVAL-005-I03 — OMISSION/HIGH.** A história não especifica o período da ausência nem como o saldo é aplicado.
  - Evidência: sem citação literal; lacuna descrita em missing_information.
  - Falta: Datas ou quantidade de dias solicitados, antecedência mínima e regra de consumo do saldo.
  - Impacto: Não é possível validar elegibilidade ou atualizar o saldo de forma previsível.
  - Encaminhamento proposto: Definir intervalo solicitado, antecedência e efeito da aprovação sobre o saldo.
- **B02-EVAL-005-I04 — OMISSION/MEDIUM.** O contexto define a necessidade de aprovação de um gestor, mas não define seus critérios ou escopo de autoridade.
  - Evidência: confirmed_rule B02-EVAL-005-R01: “O pedido deve ser aprovado por um gestor.”.
  - Falta: Critérios de elegibilidade para aprovar/recusar e definição de qual gestor tem autoridade sobre o pedido.
  - Impacto: Pedidos semelhantes podem receber decisões distintas sem regra de negócio verificável.
  - Encaminhamento proposto: Definir critérios de elegibilidade, papéis autorizados e estados de aprovação/rejeição.

**Critérios de aceite esperados**

- **B02-EVAL-005-C01 — Exibir saldo disponível no formulário (EXPLICIT).**
  - Dado: Integrante da equipe está no formulário de solicitação
  - Quando: A pessoa consulta o formulário
  - Então: O saldo de dias disponível é mostrado
  - Evidência: confirmed_rule B02-EVAL-005-R02: “O saldo de dias disponível aparece na tela do pedido.”.
  - Hipóteses: nenhuma registrada.
  - Issues relacionados: nenhum.
- **B02-EVAL-005-C02 — Enviar solicitação para decisão do gestor (INFERRED).**
  - Dado: Integrante informa o período de ausência solicitado
  - Quando: A pessoa envia o pedido
  - Então: Pedido é encaminhado ao gestor para decisão
  - Evidência: story: “quero pedir folga quando precisar”; confirmed_rule B02-EVAL-005-R01: “O pedido deve ser aprovado por um gestor.”.
  - Hipóteses: O estado intermediário e as regras de saldo não foram definidos; saldo positivo não é exigido como precondição..
  - Issues relacionados: B02-EVAL-005-I01, B02-EVAL-005-I03, B02-EVAL-005-I04.
- **B02-EVAL-005-C03 — Permitir consultar a decisão (INFERRED).**
  - Dado: Gestor tomou uma decisão sobre o pedido
  - Quando: A decisão é registrada
  - Então: Integrante consegue receber ou consultar o resultado
  - Evidência: story: “receber a decisão”; confirmed_rule B02-EVAL-005-R01: “O pedido deve ser aprovado por um gestor.”.
  - Hipóteses: Canal de comunicação e apresentação de aprovação/recusa não estão definidos..
  - Issues relacionados: B02-EVAL-005-I02, B02-EVAL-005-I04.

**Riscos esperados**

- **B02-EVAL-005-K01 — OPERATIONAL/MEDIUM.** A falta de prazo e de antecedência pode deixar equipes sem previsibilidade para cobrir ausências.
  - Impacto: Escalas e entregas podem ser planejadas com informação incompleta.
  - Justificativa: A história não define quando o pedido precisa ser feito nem quando o gestor deve decidir.
  - Mitigação proposta: Acordar antecedência e prazo de decisão com a área responsável antes de automatizar o fluxo.
  - Issues relacionados: B02-EVAL-005-I02, B02-EVAL-005-I03, B02-EVAL-005-I04.

**Perguntas esperadas**

- **B02-EVAL-005-Q01 (bloqueante sugerida; B02-EVAL-005-I01):** Quais modalidades de ausência e unidades de duração estão incluídas em folga?
- **B02-EVAL-005-Q02 (bloqueante sugerida; B02-EVAL-005-I02):** Qual prazo o gestor tem para decidir e ele é contado em dias úteis ou corridos?
- **B02-EVAL-005-Q03 (bloqueante sugerida; B02-EVAL-005-I03):** Quais datas, antecedência e regra de consumo do saldo se aplicam?
- **B02-EVAL-005-Q04 (bloqueante sugerida; B02-EVAL-005-I03):** Saldo positivo é requisito para solicitar a folga ou o saldo é apenas informativo? Quais regras determinam elegibilidade?
- **B02-EVAL-005-Q05 (bloqueante sugerida; B02-EVAL-005-I04):** Quais gestores podem decidir e quais critérios determinam aprovação ou recusa?

**Scores e justificativas da qualidade do requisito**

| Dimensão | Score | Justificativa |
|---|---:|---|
| CLARITY | 2 | Folga e rapidamente permitem interpretações centrais diferentes. |
| COMPLETENESS | 2 | O objetivo existe, mas faltam regras centrais de elegibilidade, período e decisão. |
| CONSISTENCY | 5 | Nenhuma regra fornecida contradiz outra. |
| TESTABILITY | 2 | Prazo, dados do pedido e critérios de elegibilidade não são mensuráveis. |
| ATOMICITY | 5 | A história concentra-se em solicitar uma ausência e receber uma decisão. |

**Limitações registradas**

- Não inferir modalidade, antecedência, SLA, política de desconto de saldo, saldo mínimo ou critério de aprovação.

**Leitura crítica: requisito versus gabarito**

- Requisito: Elegibilidade, critério de decisão, prazo e efeito sobre saldo não estão definidos.
- Gabarito: Foi removido saldo positivo como precondição não sustentada. Ver saldo e enviar solicitação são critérios separados; perguntas cobrem elegibilidade e autoridade de aprovação.

**Revisão humana individual — reviewer-01**

| Revisora (pseudônimo) | Data | Rubrica | Decisão | Escopo |
|---|---|---|---|---|
| reviewer-01 | 2026-12-06 | 1.0 | aprovada | Esta referência |

**Divergências e adjudicação:** revisão individual; não houve comparação interavaliadoras nem adjudicação. divergence_assessment é not_assessed_single_reviewer; lista vazia de referências não significa divergência resolvida.

Aprovação desta história — reviewer-01: aprovada em 2026-12-06; freeze autorizado.
---

### B02-EVAL-006 — Agendar instalação e ativar unidade consumidora

**Partição/categoria:** evaluation / problematic.
**Domínio:** instalação de medidor de energia.
**Rubrica/proveniência/status:** 1.0 / ai_assisted_proposal / frozen. Revisora pseudônima reviewer-01; aprovação em 2026-12-06.

**História original**

> Como cliente, quero agendar a instalação do medidor para hoje mesmo, cancelar uma visita com até 24 horas de antecedência e solicitar a ativação da unidade no mesmo pedido, para começar a usar energia o quanto antes.

**Contexto original**

> A instalação só pode ser agendada com pelo menos 48 horas de antecedência. O cancelamento deve ser solicitado com pelo menos 72 horas de antecedência da visita. A unidade consumidora só pode ser ativada depois que a instalação do medidor for concluída.

**Regras esperadas**

- **B02-EVAL-006-R01:** A instalação só pode ser agendada com pelo menos 48 horas de antecedência. Evidência: confirmed_rule B02-EVAL-006-R01: “A instalação só pode ser agendada com pelo menos 48 horas de antecedência.”.
- **B02-EVAL-006-R02:** O cancelamento deve ser solicitado com pelo menos 72 horas de antecedência da visita. Evidência: confirmed_rule B02-EVAL-006-R02: “O cancelamento deve ser solicitado com pelo menos 72 horas de antecedência da visita.”.
- **B02-EVAL-006-R03:** A unidade consumidora só pode ser ativada depois que a instalação do medidor for concluída. Evidência: confirmed_rule B02-EVAL-006-R03: “A unidade consumidora só pode ser ativada depois que a instalação do medidor for concluída.”.
- **B02-EVAL-006-R04:** A instalação do medidor deve ser solicitada para o mesmo dia. Evidência: story: “agendar a instalação do medidor para hoje mesmo”.
- **B02-EVAL-006-R05:** A pessoa espera cancelar uma visita até 24 horas antes. Evidência: story: “cancelar uma visita com até 24 horas de antecedência”.
- **B02-EVAL-006-R06:** A ativação da unidade é solicitada no mesmo pedido da instalação. Evidência: story: “solicitar a ativação da unidade no mesmo pedido”.

**Ambiguidades e lacunas esperadas**

- **B02-EVAL-006-I01 — INCONSISTENCY/HIGH.** O pedido de instalação para hoje contraria a antecedência mínima de 48 horas.
  - Evidência: story: “para hoje mesmo”; confirmed_rule B02-EVAL-006-R01: “com pelo menos 48 horas de antecedência”.
  - Falta: não há informação ausente indicada; o conflito é entre fontes explícitas.
  - Impacto: O sistema não sabe se deve aceitar a data pedida ou aplicar o limite do contexto.
  - Encaminhamento proposto: Manter as duas regras em conflito e pedir ao responsável de negócio que defina a regra aplicável; não presumir precedência.
- **B02-EVAL-006-I02 — INCONSISTENCY/HIGH.** A janela para cancelamento na história diverge da antecedência mínima no contexto.
  - Evidência: story: “cancelar uma visita com até 24 horas de antecedência”; confirmed_rule B02-EVAL-006-R02: “com pelo menos 72 horas de antecedência da visita”.
  - Falta: não há informação ausente indicada; o conflito é entre fontes explícitas.
  - Impacto: Pessoas podem receber decisões diferentes para o mesmo horário de cancelamento.
  - Encaminhamento proposto: Manter as duas janelas em conflito e pedir ao responsável de negócio que defina a regra aplicável; não presumir precedência.
- **B02-EVAL-006-I03 — NON_ATOMIC/MEDIUM.** A história agrupa agendamento, cancelamento e ativação em uma única solicitação.
  - Evidência: story: “agendar a instalação do medidor para hoje mesmo, cancelar uma visita com até 24 horas de antecedência e solicitar a ativação da unidade no mesmo pedido”.
  - Falta: não há informação ausente indicada; o conflito é entre fontes explícitas.
  - Impacto: Os critérios e estados de três etapas relacionadas ficam difíceis de revisar e testar como uma unidade.
  - Encaminhamento proposto: Separar agendamento, cancelamento e ativação em histórias ligadas pelo estado da instalação.
- **B02-EVAL-006-I04 — VAGUENESS/LOW.** O quanto antes não define uma meta verificável para ativação.
  - Evidência: story: “o quanto antes”.
  - Falta: Prazo-alvo para disponibilizar a unidade após a conclusão da instalação.
  - Impacto: A equipe não consegue avaliar atraso nem confirmar a expectativa do cliente.
  - Encaminhamento proposto: Definir um prazo mensurável ou remover a expressão de prazo da história.
- **B02-EVAL-006-I05 — AMBIGUITY/MEDIUM.** O texto reúne a solicitação de ativação ao pedido de instalação, mas a regra condiciona a ativação efetiva à conclusão do medidor.
  - Evidência: story: “solicitar a ativação da unidade no mesmo pedido”; confirmed_rule B02-EVAL-006-R03: “A unidade consumidora só pode ser ativada depois que a instalação do medidor for concluída.”.
  - Falta: Se o pedido de ativação pode ser registrado antes da instalação e qual evento/ator executa a ativação após a conclusão.
  - Impacto: Pode-se confundir registrar uma intenção de ativação com executar a ativação da unidade.
  - Encaminhamento proposto: Distinguir registro do pedido e execução da ativação; definir o evento que libera a execução.

**Critérios de aceite esperados**

- **B02-EVAL-006-C01 — Aplicar regra de agendamento após decisão de negócio (SUGGESTED).**
  - Dado: Responsável de negócio definiu a antecedência aplicável
  - Quando: Cliente informa uma data de instalação
  - Então: Sistema aceita somente datas que respeitam a regra definida
  - Evidência: story: “agendar a instalação do medidor para hoje mesmo”; confirmed_rule B02-EVAL-006-R01: “A instalação só pode ser agendada com pelo menos 48 horas de antecedência.”.
  - Hipóteses: Nenhuma precedência entre história e contexto é assumida; a antecedência aplicável permanece pendente..
  - Issues relacionados: B02-EVAL-006-I01.
- **B02-EVAL-006-C02 — Aplicar regra de cancelamento após decisão de negócio (SUGGESTED).**
  - Dado: Responsável de negócio definiu a janela de cancelamento aplicável
  - Quando: Cliente solicita cancelamento de uma visita
  - Então: Sistema aplica a janela aprovada
  - Evidência: story: “cancelar uma visita com até 24 horas de antecedência”; confirmed_rule B02-EVAL-006-R02: “O cancelamento deve ser solicitado com pelo menos 72 horas de antecedência da visita.”.
  - Hipóteses: Nenhuma precedência entre história e contexto é assumida; 24h e 72h permanecem em conflito..
  - Issues relacionados: B02-EVAL-006-I02.
- **B02-EVAL-006-C03 — Bloquear execução da ativação antes da instalação (EXPLICIT).**
  - Dado: Instalação do medidor ainda não foi concluída
  - Quando: Alguém tenta executar a ativação da unidade
  - Então: Unidade não é ativada
  - Evidência: confirmed_rule B02-EVAL-006-R03: “A unidade consumidora só pode ser ativada depois que a instalação do medidor for concluída.”.
  - Hipóteses: nenhuma registrada.
  - Issues relacionados: B02-EVAL-006-I05.
- **B02-EVAL-006-C04 — Separar pedido de ativação de sua execução (SUGGESTED).**
  - Dado: Pedido de instalação contém solicitação de ativação e a instalação ainda não foi concluída
  - Quando: O pedido é registrado
  - Então: A solicitação pode ser distinguida da ativação efetiva; Ativação não é executada antes da conclusão da instalação
  - Evidência: story: “solicitar a ativação da unidade no mesmo pedido”; confirmed_rule B02-EVAL-006-R03: “A unidade consumidora só pode ser ativada depois que a instalação do medidor for concluída.”.
  - Hipóteses: Registrar a solicitação antes da conclusão é uma proposta de separação; o texto não define se ela é aceita ou fica pendente..
  - Issues relacionados: B02-EVAL-006-I05.

**Riscos esperados**

- **B02-EVAL-006-K01 — OPERATIONAL/HIGH.** Aplicar janelas conflitantes pode deslocar visitas ou acionar equipes em datas que o sistema não deveria aceitar.
  - Impacto: O cliente pode perder uma visita ou a distribuidora pode despachar equipe para uma solicitação inválida.
  - Justificativa: A história e o contexto mantêm janelas incompatíveis; nenhum texto tem precedência definida. O pedido de ativação também não esclarece execução.
  - Mitigação proposta: Solicitar decisão de negócio para as janelas e separar o estado de pedido do evento de execução da ativação.
  - Issues relacionados: B02-EVAL-006-I01, B02-EVAL-006-I02, B02-EVAL-006-I05.

**Perguntas esperadas**

- **B02-EVAL-006-Q01 (bloqueante sugerida; B02-EVAL-006-I01):** Pedidos para o mesmo dia devem ser recusados ou existe uma exceção às 48 horas? Qual regra prevalece?
- **B02-EVAL-006-Q02 (bloqueante sugerida; B02-EVAL-006-I02):** O cancelamento exige 24 ou 72 horas? Qual regra prevalece?
- **B02-EVAL-006-Q03 (não bloqueante sugerida; B02-EVAL-006-I03):** Agendamento, cancelamento e ativação serão fluxos separados?
- **B02-EVAL-006-Q04 (não bloqueante sugerida; B02-EVAL-006-I04):** Qual prazo mensurável define quando a unidade deve estar disponível após a instalação?
- **B02-EVAL-006-Q05 (bloqueante sugerida; B02-EVAL-006-I05):** O pedido de ativação pode ser registrado antes da instalação? Qual evento e responsável executam a ativação depois da conclusão?

**Scores e justificativas da qualidade do requisito**

| Dimensão | Score | Justificativa |
|---|---:|---|
| CLARITY | 2 | A história apresenta janelas incompatíveis e termos temporais vagos. |
| COMPLETENESS | 2 | A precedência das janelas e as etapas entre pedido e execução da ativação não estão definidas. |
| CONSISTENCY | 1 | A solicitação para hoje e a janela de 24h contradizem as regras contextuais de 48h e 72h. |
| TESTABILITY | 1 | Não é possível decidir quais datas são aceitas nem quando a ativação deve ser executada. |
| ATOMICITY | 2 | A história reúne vários objetivos independentes: agendar, cancelar e solicitar ativação. |

**Limitações registradas**

- Nenhuma precedência entre história e contexto foi decidida.
- Registro do pedido e execução da ativação são conceitos distintos; evento e prazo de execução continuam pendentes.

**Leitura crítica: requisito versus gabarito**

- Requisito: História e contexto mantêm janelas conflitantes; solicitação e execução da ativação têm timing indefinido.
- Gabarito: A versão anterior escolhia implicitamente o contexto. Agora nenhuma fonte tem precedência; o critério explicita bloqueio da execução antes da instalação concluída e separa solicitação de ativação.

**Revisão humana individual — reviewer-01**

| Revisora (pseudônimo) | Data | Rubrica | Decisão | Escopo |
|---|---|---|---|---|
| reviewer-01 | 2026-12-06 | 1.0 | aprovada | Esta referência |

**Divergências e adjudicação:** revisão individual; não houve comparação interavaliadoras nem adjudicação. divergence_assessment é not_assessed_single_reviewer; lista vazia de referências não significa divergência resolvida.

Aprovação desta história — reviewer-01: aprovada em 2026-12-06; freeze autorizado.
---

## Protocolo de achados adicionais em avaliações futuras

O pareamento estrito usa somente o gabarito da versão congelada. Achados
gerados sem equivalência permanecem em unmatched_generated_issue_ids e
contam como FP nas métricas estritas, mesmo se uma revisão suplementar os
considerar semanticamente válidos. Duas revisoras registram evidência
literal e justificativa; uma terceira adjudica cada item como
semantically_valid_additional, unsupported_or_invalid ou duplicate.
Exija decisão para todos os itens não pareados. O relatório suplementar
mostra numerador/denominador separadamente e não altera TP/FP/FN, precisão,
recall ou F1. Consulte research/evaluation/README.md e
docs/EXPERIMENT_PROTOCOL.md.

## Aprovação e freeze

| Campo | Registro |
|---|---|
| Conteúdo dos gabaritos aprovado | 0.2.0, sem alteração nesta revisão |
| Pacote congelado | 0.2.1 |
| Rubrica | 1.0 |
| Protocolo experimental / anotação | 2.1 / 1.1 |
| Modalidade | Uma revisora humana; gabarito elaborado com assistência de IA |
| Revisora pseudônima / data | reviewer-01 / 2026-12-06 |
| Decisão | Aprovação explícita das oito referências e autorização de freeze |
| Divergências/adjudicação | Não avaliadas entre pares; nenhuma adjudicação alegada |
| Limitações | Uma revisora; concordância interavaliadoras não medida; rascunhos dos gabaritos assistidos por IA |
| Estado no manifesto | frozen |

O nome pessoal não foi incluído no corpus; reviewer-01 é o pseudônimo de
registro. Os hashes dos arquivos de história e o digest semântico dos
gabaritos confirmam que o conteúdo aprovado 0.2.0 foi preservado. Nenhuma
chamada Gemini ou inferência experimental foi realizada.
