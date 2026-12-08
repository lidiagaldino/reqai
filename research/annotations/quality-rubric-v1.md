# Rubrica oficial de qualidade para B02

Version: 1.0
Fonte normativa: seção 3 de docs/AI_ENGINE_SPEC.md, versão 2.0.
Escala ordinal independente por dimensão. Não somar nem calcular score geral.

| Dimensão | 1 — crítica | 2 — insuficiente | 3 — parcial | 4 — adequada com ajuste | 5 — adequada |
|---|---|---|---|---|---|
| CLARITY | Incompreensível. | Múltiplas leituras centrais. | Interpretação provável, mas há termos vagos. | Detalhe menor ambíguo. | Termos claros. |
| COMPLETENESS | Objetivo ausente. | Regra central ausente. | Algumas condições ausentes. | Lacuna secundária. | Regras necessárias presentes no contexto. |
| CONSISTENCY | Contradição impede execução. | Contradição central. | Conflito localizado. | Pequena tensão resolvível. | Sem conflito identificado. |
| TESTABILITY | Nenhum resultado verificável. | Resultado essencial subjetivo. | Parte verificável. | Ajuste menor de mensuração. | Resultados verificáveis. |
| ATOMICITY | Objetivos incompatíveis. | Vários objetivos independentes. | Escopo parcialmente misturado. | Pequena divisão opcional. | Objetivo único. |

N/A somente quando não há base suficiente para avaliar uma dimensão, com
justificativa. A nota avalia a história junto ao contexto, não a qualidade ou
completude do gabarito. Erro de evidência, omissão de um critério ou decisão
de anotação são pendências do gabarito e não reduzem automaticamente a nota
do requisito.

## Histórico

- 1.0: snapshot da rubrica oficial usado para revisar as referências B02
  versão 0.2.0. Revisões futuras da rubrica criam nova versão; não reescrevem
  resultados vinculados a esta.
