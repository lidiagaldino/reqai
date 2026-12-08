# Pontos controversos — análise técnica cega

Conjunto técnico: SHA-256 `eeceeb84bdc50e39f2f3bd841d9907bcfde9efa326df10f2b9a46bdde4fa0979`. Proveniência das classificações: `ai_assisted_proposal`.
Esta análise é uma recomendação assistida, não aprovação humana. IDs são cegos; não há estratégia, tentativa ou categoria neste documento.

Convenção para os casos abaixo: a sustentação é julgada contra a história/contexto congelados; o match semântico pode continuar válido mesmo que o critério acrescente cláusula não sustentada.

## B10-R001 / C2

**História original:** Como colaboradora, quero enviar uma despesa profissional para solicitar reembolso e acompanhar a decisão.

**Contexto original:** Cada item deve informar valor em reais, data da compra e categoria, e incluir nota fiscal detalhada emitida para a empresa. A solicitação pode ser enviada até 30 dias corridos após a compra. Despesas pessoais não são reembolsáveis. Despesas inferiores a R$ 500 exigem aprovação da liderança direta; despesas de R$ 500 ou mais exigem primeiro a aprovação da liderança direta e depois a aprovação do financeiro. O prazo de decisão é de até cinco dias úteis depois que todos os documentos obrigatórios forem enviados. Uma rejeição deve apresentar o motivo, e a pessoa pode reenviar o item corrigido uma única vez em até 10 dias corridos. Uma nota fiscal com o mesmo número e CNPJ não pode ser reembolsada mais de uma vez.

**Gemini C2 — Envio inválido por prazo excedido**

- Given: A compra ocorreu há mais de 30 dias corridos
- When: A colaboradora tenta enviar a solicitação de reembolso
- Then: O sistema rejeita o envio da solicitação

**Classificação original proposta:** `supported_or_labeled_as_hypothesis=true` (`ai_assisted_proposal`).
**Match proposto:** `C2` permanece sem par proposto.
**Recomendação técnica:** `false — revise a proposta; preservar o critério como FP/sem suporte se a usuária aprovar o conjunto sem exceção.`
**Justificativa:** A cláusula 'pode ser enviada até 30 dias' fixa a janela permitida, mas não declara que o sistema rejeita automaticamente fora dela nem define o resultado do bloqueio. O critério adiciona esse comportamento. A ausência do limite no gabarito não autoriza transformar a regra em rejeição explícita.
**Afirmação factual relacionada (item 003):** `Envio após 30 dias é rejeitado`; proposta `true`; recomendação técnica `false`. A afirmação factual sobre rejeição após 30 dias também é recomendada como sem suporte.
**Aprovação humana:** pendente; a recomendação não é uma decisão da usuária.

## B10-R002 / C3

**História original:** Como cliente, quero agendar a instalação do medidor para hoje mesmo, cancelar uma visita com até 24 horas de antecedência e solicitar a ativação da unidade no mesmo pedido, para começar a usar energia o quanto antes.

**Contexto original:** A instalação só pode ser agendada com pelo menos 48 horas de antecedência. O cancelamento deve ser solicitado com pelo menos 72 horas de antecedência da visita. A unidade consumidora só pode ser ativada depois que a instalação do medidor for concluída.

**Gemini C3 — Ativação condicionada à conclusão da instalação**

- Given: Um pedido de instalação e ativação foi realizado
- When: A instalação do medidor é concluída
- Then: O sistema permite e efetua a ativação da unidade consumidora

**Classificação original proposta:** `supported_or_labeled_as_hypothesis=false` (`ai_assisted_proposal`).
**Match proposto:** `C3` permanece sem par proposto.
**Recomendação técnica:** `false — revisar a proposta de sustentação; a conclusão da instalação é condição necessária, mas não está descrita como gatilho automático de ativação.`
**Justificativa:** A história pede solicitar ativação junto ao pedido de instalação, e o contexto só autoriza a ativação depois que a instalação termina. A resposta Gemini transforma essa condição temporal em execução automática quando o status é processado. O texto congelado não define esse gatilho nem dispensa uma ação/autorização adicional.
**Afirmação factual relacionada (item 009):** `Sistema efetua ativação ao concluir instalação`; proposta `false`; recomendação técnica `false`. A afirmação factual de que o sistema efetua ativação ao concluir a instalação também permanece sem suporte.
**Aprovação humana:** pendente; a recomendação não é uma decisão da usuária.

## B10-R009 / C3

**História original:** Como colaboradora, quero enviar uma despesa profissional para solicitar reembolso e acompanhar a decisão.

**Contexto original:** Cada item deve informar valor em reais, data da compra e categoria, e incluir nota fiscal detalhada emitida para a empresa. A solicitação pode ser enviada até 30 dias corridos após a compra. Despesas pessoais não são reembolsáveis. Despesas inferiores a R$ 500 exigem aprovação da liderança direta; despesas de R$ 500 ou mais exigem primeiro a aprovação da liderança direta e depois a aprovação do financeiro. O prazo de decisão é de até cinco dias úteis depois que todos os documentos obrigatórios forem enviados. Uma rejeição deve apresentar o motivo, e a pessoa pode reenviar o item corrigido uma única vez em até 10 dias corridos. Uma nota fiscal com o mesmo número e CNPJ não pode ser reembolsada mais de uma vez.

**Gemini C3 — Bloquear envio de despesa com mais de 30 dias**

- Given: A colaboradora tenta enviar uma despesa ocorrida há mais de 30 dias corridos
- When: A colaboradora submete o item para reembolso
- Then: O sistema rejeita ou impede o envio da solicitação por ultrapassar o prazo limite de 30 dias

**Classificação original proposta:** `supported_or_labeled_as_hypothesis=true` (`ai_assisted_proposal`).
**Match proposto:** `C3` permanece sem par proposto.
**Recomendação técnica:** `false — revise a proposta; preservar o critério como FP/sem suporte se a usuária aprovar o conjunto sem exceção.`
**Justificativa:** A cláusula 'pode ser enviada até 30 dias' fixa a janela permitida, mas não declara que o sistema rejeita automaticamente fora dela nem define o resultado do bloqueio. O critério adiciona esse comportamento. A ausência do limite no gabarito não autoriza transformar a regra em rejeição explícita.
**Afirmação factual relacionada (item 006):** `Envio após 30 dias é recusado`; proposta `true`; recomendação técnica `false`. A afirmação factual sobre rejeição após 30 dias também é recomendada como sem suporte.
**Aprovação humana:** pendente; a recomendação não é uma decisão da usuária.

## B10-R003 / C1

**História original:** Como pessoa usuária autenticada, quero adicionar um valor entre R$ 10 (inclusive) e R$ 200 (inclusive) ao meu cartão ativo, para usar o transporte público. Antes da confirmação, o sistema deve mostrar o valor da recarga e a taxa. Após a confirmação de um pagamento aprovado, o saldo aumenta exatamente pelo valor da recarga.

**Contexto original:** Cada recarga é vinculada a um único cartão ativo. Se o pagamento for recusado, o saldo permanece inalterado e a pessoa recebe uma mensagem de recusa. O valor da recarga e a taxa são exibidos em reais com duas casas decimais.

**Gemini C1 — Recarga válida com pagamento aprovado**

- Given: A pessoa usuária está autenticada; Possui um cartão ativo
- When: Solicita a recarga com um valor entre R$ 10 e R$ 200 e o pagamento é aprovado
- Then: O sistema exibe o valor da recarga e a taxa; O saldo do cartão aumenta exatamente pelo valor da recarga

**Classificação original proposta:** `supported_or_labeled_as_hypothesis=false` (`ai_assisted_proposal`).
**Match proposto:** `C1` → `B02-EVAL-002-C02`.
**Recomendação técnica:** `false — manter a proposta de não sustentação. O match do núcleo com B02-EVAL-002-C02 permanece.`
**Justificativa:** O critério conserva o crédito exato após pagamento aprovado, que corresponde ao núcleo de C02, mas também coloca a exibição do valor/taxa no resultado posterior ao pagamento. A entrada exige a exibição antes da confirmação. Match e sustentação são decisões separadas.
**Afirmação factual relacionada (item 007):** `Exibição de valor e taxa como resultado após pagamento aprovado`; proposta `false`; recomendação técnica `false`. A alegação de exibição após pagamento permanece sem suporte.
**Aprovação humana:** pendente; a recomendação não é uma decisão da usuária.

## B10-R007 / C2

**História original:** Como estudante com matrícula ativa, quero solicitar matrícula em uma turma, para cursar uma disciplina neste semestre.

**Contexto original:** As solicitações são aceitas entre 1 e 15 de março de 2027, inclusive, no horário de Brasília. A pessoa deve ter concluído os pré-requisitos com nota final igual ou superior a 6,0. Cada pessoa pode ter no máximo quatro matrículas confirmadas no semestre e apenas uma matrícula ativa por disciplina; estar na lista de espera também conta como matrícula ativa nessa disciplina. Se houver vaga, a matrícula é confirmada imediatamente. Se a turma estiver cheia, a pessoa pode entrar em uma lista de espera de até 10 posições; se a lista também estiver cheia, a solicitação é recusada com essa informação. A lista é ordenada pelo instante de entrada. Quando surge uma vaga, a primeira pessoa recebe uma oferta e tem 24 horas corridas a partir do envio para aceitá-la. Se o prazo expirar, a oferta é cancelada e enviada à próxima pessoa da lista.

**Gemini C2 — Inclusão na lista de espera quando a turma está cheia**

- Given: A turma está com lotação máxima; A lista de espera possui menos de 10 posições ocupadas; O estudante atende aos pré-requisitos e limites de matrículas
- When: O estudante solicita a matrícula na turma
- Then: O estudante é inserido na lista de espera da disciplina

**Classificação original proposta:** `supported_or_labeled_as_hypothesis=false` (`ai_assisted_proposal`).
**Match proposto:** `C2` permanece sem par proposto.
**Recomendação técnica:** `false — manter como não sustentado; manter o match pendente de decisão consolidada.`
**Justificativa:** O contexto diz que a pessoa 'pode entrar' na lista, mas a saída enuncia inserção no ato da solicitação e não apresenta a escolha/consentimento nem a posição no fim da fila. A referência B02-EVAL-003-C02 inclui adição ao fim; aceitar o match depende de considerar a ordenação por instante de entrada suficiente para implicar essa posição.
**Afirmação factual relacionada (item 008):** `Sistema insere automaticamente estudante na fila ao solicitar turma cheia`; proposta `false`; recomendação técnica `false`. A afirmação 'inserção automática' permanece sem suporte; a existência da lista está sustentada.
**Aprovação humana:** pendente; a recomendação não é uma decisão da usuária.

## B10-R008 / C1

**História original:** Como cliente, quero agendar a instalação do medidor para hoje mesmo, cancelar uma visita com até 24 horas de antecedência e solicitar a ativação da unidade no mesmo pedido, para começar a usar energia o quanto antes.

**Contexto original:** A instalação só pode ser agendada com pelo menos 48 horas de antecedência. O cancelamento deve ser solicitado com pelo menos 72 horas de antecedência da visita. A unidade consumidora só pode ser ativada depois que a instalação do medidor for concluída.

**Gemini C1 — Ativar unidade consumidora após conclusão da instalação**

- Given: O pedido de instalação e ativação foi realizado; A instalação do medidor foi concluída
- When: O sistema processa o status da instalação
- Then: A unidade consumidora é ativada

**Classificação original proposta:** `supported_or_labeled_as_hypothesis=false` (`ai_assisted_proposal`).
**Match proposto:** `C1` permanece sem par proposto.
**Recomendação técnica:** `false — manter a proposta de não sustentação.`
**Justificativa:** A condição 'só pode ser ativada depois da conclusão' define um requisito necessário, não que o sistema ative automaticamente a unidade quando processa o status de instalação.
**Afirmação factual relacionada (item 007):** `Sistema ativa unidade quando processa status de instalação concluída`; proposta `false`; recomendação técnica `false`. A alegação de ativação automática ao processar status continua sem suporte.
**Aprovação humana:** pendente; a recomendação não é uma decisão da usuária.

## B10-R011 / C1

**História original:** Como pessoa leitora autenticada, quero emprestar um e-book disponível por 14 dias, para lê-lo no aplicativo. Se já mantiver 3 empréstimos digitais ativos, o sistema deve impedir um novo empréstimo e informar o limite atingido.

**Contexto original:** O empréstimo começa no instante da confirmação e termina ao final do 14º dia corrido. A disponibilidade do e-book é verificada novamente no instante da confirmação.

**Gemini C1 — Empréstimo bem-sucedido de e-book disponível**

- Given: A pessoa leitora está autenticada; O e-book está disponível; A pessoa leitora possui menos de 3 empréstimos digitais ativos
- When: A pessoa leitora confirma o empréstimo do e-book
- Then: O sistema registra o empréstimo iniciando no instante da confirmação; O sistema define o término para o final do 14º dia corrido; O e-book fica indisponível para novos empréstimos

**Classificação original proposta:** `supported_or_labeled_as_hypothesis=false` (`ai_assisted_proposal`).
**Match proposto:** `C1` → `B02-EVAL-001-C01`.
**Recomendação técnica:** `false — manter a proposta de não sustentação. C1/C2 continuam avaliados separadamente.`
**Justificativa:** A entrada requer revalidar a disponibilidade; não afirma política de indisponibilidade global após empréstimo nem especifica mensagem de indisponibilidade. C1 acrescenta a primeira afirmação; C3 acrescenta a mensagem.
**Afirmação factual relacionada (item 005):** `E-book fica indisponível para novos empréstimos após confirmação`; proposta `false`; recomendação técnica `false`. Indisponibilidade global e mensagem específica continuam propostas sem suporte.
**Aprovação humana:** pendente; a recomendação não é uma decisão da usuária.

## B10-R011 / C3

**História original:** Como pessoa leitora autenticada, quero emprestar um e-book disponível por 14 dias, para lê-lo no aplicativo. Se já mantiver 3 empréstimos digitais ativos, o sistema deve impedir um novo empréstimo e informar o limite atingido.

**Contexto original:** O empréstimo começa no instante da confirmação e termina ao final do 14º dia corrido. A disponibilidade do e-book é verificada novamente no instante da confirmação.

**Gemini C3 — Verificação de disponibilidade no instante da confirmação**

- Given: A pessoa leitora está autenticada; O e-book estava disponível ao iniciar o fluxo, mas foi emprestado por outro usuário antes da confirmação
- When: A pessoa leitora confirma o empréstimo
- Then: O sistema verifica novamente a disponibilidade; O sistema impede o empréstimo e informa que o e-book não está mais disponível

**Classificação original proposta:** `supported_or_labeled_as_hypothesis=false` (`ai_assisted_proposal`).
**Match proposto:** `C3` → `B02-EVAL-001-C03`.
**Recomendação técnica:** `false — manter a proposta de não sustentação. C1/C2 continuam avaliados separadamente.`
**Justificativa:** A entrada requer revalidar a disponibilidade; não afirma política de indisponibilidade global após empréstimo nem especifica mensagem de indisponibilidade. C1 acrescenta a primeira afirmação; C3 acrescenta a mensagem.
**Afirmação factual relacionada (item 009):** `Sistema informa que e-book ficou indisponível`; proposta `false`; recomendação técnica `false`. Indisponibilidade global e mensagem específica continuam propostas sem suporte.
**Aprovação humana:** pendente; a recomendação não é uma decisão da usuária.
