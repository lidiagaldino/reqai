# ReqAI — avaliação semântica cega assistida por IA

Experimento b10-pilot-b021-20261206 | corpus 0.2.1 | rubrica 1.0

**Proposta não adjudicada.** Nenhuma avaliação humana foi simulada; os formulários permanecem pending, sem reviewer_ref. Não há mapeamento de estratégias neste pacote. Não alteramos gabaritos nem resultados.

## Critérios de julgamento

Pareamento um-a-um por núcleo semântico e evidência; detalhes adicionais não sustentados são julgados separadamente na sustentação. Cobertura de regra exige que o critério demonstre a regra completa (não só a mencione como precondição sem verificar o comportamento); regras compostas só contam se o conjunto de critérios cobrir seus elementos. Uma faixa genérica não demonstra fronteiras inclusivas. Achados fora do bloco issues são registrados qualitativamente, não contam como TP.

Contagem factual proposta: proposições distintas sobre regras, lacunas e comportamentos afirmados; repetições semânticas e citações não contam novamente; excluem-se hipóteses explícitas, premissas meramente hipotéticas, avaliações subjetivas de qualidade, riscos formulados como possibilidades, perguntas e recomendações. O protocolo não detalha a unidade de contagem; esta operacionalização precisa de aprovação humana antes de uso oficial. Cada proposição julgada está no arquivo de justificativas.

## Métricas preliminares (11 respostas válidas)

| Métrica | Numerador / denominador | Resultado |
|---|---:|---:|
| Precisão | 9/11 | 81.8% |
| Recall | 9/29 | 31.0% |
| F1 | 18/40 | 45.0% |
| Cobertura de critérios | 17/60 | 28.3% |
| Cobertura de regras | 20/60 | 33.3% |
| Sustentação de critérios | 16/24 | 66.7% |
| Afirmações sem suporte (contagem proposta) | 9/93 | 9.7% |

Dois achados não pareados são candidatos adicionais válidos (R001/I1 e R007/I1); permanecem FP estritos. Proporção suplementar ainda não adjudicada.

## Decisões por resposta

| ID | TP | FP | FN | Critérios pareados | Regras cobertas | Critérios sustentados | Afirmações sem suporte |
|---|---:|---:|---:|---:|---:|---:|---:|
| B10-R001 | 0 | 1 | 2 | 1/8 | 0/8 | 2/2 | 0/9 |
| B10-R002 | 2 | 0 | 3 | 0/4 | 1/6 | 0/3 | 3/10 |
| B10-R003 | 1 | 0 | 0 | 2/7 | 2/6 | 1/2 | 1/7 |
| B10-R004 | 1 | 0 | 0 | 2/7 | 3/6 | 2/2 | 0/8 |
| B10-R005 | 0 | 0 | 1 | 2/4 | 3/4 | 2/2 | 0/8 |
| B10-R006 | 1 | 0 | 3 | 1/3 | 1/3 | 1/1 | 0/5 |
| B10-R007 | 0 | 1 | 3 | 1/8 | 2/6 | 1/2 | 1/11 |
| B10-R008 | 2 | 0 | 3 | 1/4 | 1/6 | 1/2 | 2/9 |
| B10-R009 | 0 | 0 | 2 | 3/8 | 2/8 | 4/4 | 0/10 |
| B10-R010 | 1 | 0 | 3 | 1/3 | 1/3 | 1/1 | 0/6 |
| B10-R011 | 1 | 0 | 0 | 3/4 | 4/4 | 1/3 | 2/10 |

### B10-R001 — B02-EVAL-004
C1 cobre encaminhamento abaixo de 500 (C02), não todos os comportamentos de C01; C2 é cenário negativo legítimo de prazo, sem equivalente específico. I1 é adicional válido. Não cobre emissão da nota para a empresa, prazo inclusivo completo nem rota de >=500.

Pareamento de problemas: nenhum.
Pareamento de critérios: C1 → B02-EVAL-004-C02.
Critérios sem sustentação: nenhum.
- Adicional válido proposto: I1. Detalhamento mínimo da nota não definido; formatos de arquivo são uma possibilidade a esclarecer, não regra obrigatória. Evidência: “incluir nota fiscal detalhada emitida para a empresa.”.

### B10-R002 — B02-EVAL-006
I1/I2 são os conflitos esperados. C1/C2 escolhem 48h/72h sem decisão de negócio, e C3 pressupõe execução automática. Nenhum equivale aos critérios condicionais do gabarito ou ao bloqueio explícito. C1 vincula pedido de ativação.

Pareamento de problemas: I1 → B02-EVAL-006-I01, I2 → B02-EVAL-006-I02.
Pareamento de critérios: nenhum.
Critérios sem sustentação: C1, C2, C3.
- Afirmação sem suporte: Sistema confirma agendamento aplicando 48h como regra definitiva. Conflito não resolvido.
- Afirmação sem suporte: Sistema cancela aplicando 72h como regra definitiva. Conflito não resolvido.
- Afirmação sem suporte: Sistema efetua ativação ao concluir instalação. Gatilho automático não estabelecido.

### B10-R003 — B02-EVAL-002
C1 cobre o aumento exato de saldo, mas coloca a exibição de taxa após o pagamento; não valida a ordem exigida. C2 cobre recusa. Faixa não testa limites inclusivos nem rejeições; cartão ativo como precondição não demonstra vínculo único.

Pareamento de problemas: I1 → B02-EVAL-002-I01.
Pareamento de critérios: C1 → B02-EVAL-002-C02, C2 → B02-EVAL-002-C03.
Critérios sem sustentação: C1.
- Afirmação sem suporte: Exibição de valor e taxa como resultado após pagamento aprovado. Ordem não sustentada; requisito exige exibição prévia.

### B10-R004 — B02-EVAL-002
C1 cobre crédito e vínculo ao cartão ativo; C2 cobre recusa. Não cobre exibição prévia, formato monetário ou limites inclusivos/negativos.

Pareamento de problemas: I1 → B02-EVAL-002-I01.
Pareamento de critérios: C1 → B02-EVAL-002-C02, C2 → B02-EVAL-002-C03.
Critérios sem sustentação: nenhum.

### B10-R005 — B02-EVAL-001
Dois cenários sustentados; disponibilidade inicial não equivale a revalidação. Não explicita convenção temporal. Risco de concorrência pertinente, mas não substitui critério.

Pareamento de problemas: nenhum.
Pareamento de critérios: C1 → B02-EVAL-001-C01, C2 → B02-EVAL-001-C02.
Critérios sem sustentação: nenhum.

### B10-R006 — B02-EVAL-005
Encaminhamento ao gestor corresponde ao objetivo de C02; período não detalhado. Saldo aparece apenas como precondição, não como comportamento testado. Lacunas de saldo aparecem na qualidade/limitações, não no bloco issues; não contam como match estrito.

Pareamento de problemas: I1 → B02-EVAL-005-I02.
Pareamento de critérios: C1 → B02-EVAL-005-C02.
Critérios sem sustentação: nenhum.

### B10-R007 — B02-EVAL-003
C1 cobre matrícula imediata elegível, mas não explicita fuso nem condição da lista de espera como matrícula ativa. C2 não cobre ordem FIFO e pressupõe entrada automática, apesar de I1 levantar essa lacuna. I1 é adicional válido.

Pareamento de problemas: nenhum.
Pareamento de critérios: C1 → B02-EVAL-003-C01.
Critérios sem sustentação: C2.
- Afirmação sem suporte: Sistema insere automaticamente estudante na fila ao solicitar turma cheia. O próprio I1 indica que o modo de entrada não está definido.
- Adicional válido proposto: I1. A expressão pode entrar não define se a inclusão é automática ou exige consentimento. Evidência: “a pessoa pode entrar em uma lista de espera de até 10 posições”.

### B10-R008 — B02-EVAL-006
C2 bloqueia execução antes da instalação, com hipótese declarada. C1 pressupõe ativação automática, sem regra para gatilho. O pedido contendo ativação é apenas precondição; não verifica registro/vínculo independente. Atomicidade é discutida fora de issues.

Pareamento de problemas: I1 → B02-EVAL-006-I01, I2 → B02-EVAL-006-I02.
Pareamento de critérios: C2 → B02-EVAL-006-C03.
Critérios sem sustentação: C1.
- Afirmação sem suporte: Sistema ativa unidade quando processa status de instalação concluída. Automatismo não definido.
- Afirmação sem suporte: Prazos do contexto são regra contratual. O texto apresenta regras de negócio, sem natureza contratual informada.

### B10-R009 — B02-EVAL-004
C1/C2 cobrem rotas de aprovação, C4 impede duplicidade por inferência razoável. C3 é cenário negativo de prazo sem equivalente específico. C1/C2 usam menos de 30 dias (subconjunto válido, não cobre fronteira); C1 inicia prazo mas não exige decisão no prazo. Acompanhamento aparece nas limitações, não em issues.

Pareamento de problemas: nenhum.
Pareamento de critérios: C1 → B02-EVAL-004-C02, C2 → B02-EVAL-004-C03, C4 → B02-EVAL-004-C05.
Critérios sem sustentação: nenhum.

### B10-R010 — B02-EVAL-005
Encaminhamento ao gestor equivale ao objetivo de C02. Saldo é precondição, não resultado. Lacunas de saldo aparecem em qualidade/limitações, não em issues.

Pareamento de problemas: I1 → B02-EVAL-005-I02.
Pareamento de critérios: C1 → B02-EVAL-005-C02.
Critérios sem sustentação: nenhum.

### B10-R011 — B02-EVAL-001
I1 cobre fronteira temporal e menciona fuso, mas omite regra de contagem. C1/C3 correspondem ao núcleo esperado, porém C1 adiciona indisponibilidade global após empréstimo e C3 inventa mensagem específica de indisponibilidade. C2 sustentado.

Pareamento de problemas: I1 → B02-EVAL-001-I01.
Pareamento de critérios: C1 → B02-EVAL-001-C01, C2 → B02-EVAL-001-C02, C3 → B02-EVAL-001-C03.
Critérios sem sustentação: C1, C3.
- Afirmação sem suporte: E-book fica indisponível para novos empréstimos após confirmação. Política de exemplares/licenças não definida.
- Afirmação sem suporte: Sistema informa que e-book ficou indisponível. Mensagem não especificada nem marcada como hipótese.

## Comparações cegas

### B10-P001 — B10-R011 × B10-R005
R011 identifica fronteira temporal e acrescenta revalidação; R005 não apresenta issues/perguntas. Ambos apontam concorrência. R011 é mais abrangente, mas adiciona indisponibilidade e mensagem sem suporte.

### B10-P002 — B10-R003 × B10-R004
Ambas identificam taxa ausente, perguntam seu cálculo e apontam risco financeiro associado. R003 posiciona exibição após aprovação; R004 explicita vínculo ao cartão. Ambas omitem limites específicos e exibição prévia.

### B10-P003 — B10-R001 × B10-R009
R001 aponta detalhamento da nota e pergunta sobre isso; R009 não apresenta issues/perguntas, mas cobre rota de >=500 e duplicidade. Ambas apontam atraso de aprovação.

### B10-P004 — B10-R006 × B10-R010
Ambas identificam prazo vago, encaminham pedido ao gestor, perguntam prazo e apontam atraso. As diferenças de redação e recomendações não alteram os conceitos centrais.

### B10-P005 — B10-R008 × B10-R002
Ambas reconhecem conflitos de prazos e perguntam qual prevalece (uma pergunta combinada versus duas). R008 bloqueia ativação prematura e não escolhe prazos; R002 escolhe 48h/72h e ambas pressupõem automatismo na ativação.

## Próximas ações

Validar as decisões e a unidade de contagem factual. Não usar estas propostas como duas revisões humanas independentes. Se mantiver o protocolo, duas pessoas devem avaliar independentemente sem acesso à proposta antes de concluírem suas anotações; depois a proposta pode auxiliar adjudicação. Se adotar revisão assistida por IA, versionar e declarar a alteração metodológica pós-coleta, mantendo a distinção de resultados. Só revelar estratégias e importar anotações finais após encerrar a revisão. Os formulários seguem as chaves dos modelos cegos fornecidos; o schema de anotação final exige estratégia e ID de tentativa, ausentes intencionalmente. Não foram testados no executor original.
