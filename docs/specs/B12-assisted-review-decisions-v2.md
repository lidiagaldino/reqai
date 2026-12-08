# B12 — Revisão versionada das decisões assistidas v2.0

- **Estado:** implementação validada; aprovação humana pendente.
- **Experimento:** `b10-pilot-b021-20261206`.
- **Rastreabilidade:** RF-19/RF-20, T19/T20, B10/B12.
- **Dependências:** B02 congelado v0.2.1, método B12 v0.1 aprovado pós-coleta e tooling B12 v1.0.
- **Proveniência:** `ai_assisted_proposal`; aprovação humana das classificações continua pendente.

## Objetivo e escopo

Criar uma versão imutável v2 do conjunto técnico cego a partir de v1, aplicando as seis alterações
solicitadas pela usuária e os registros dependentes necessários para o pareamento R007-C2/C02.
Preservar v1, histórias, respostas, gabaritos, resultados experimentais e método de avaliação.

Esclarecer a interpretação operacional já usada pela métrica: uma regra é coberta quando há ao menos
um critério gerado associado; isso indica presença de representação e não cobertura completa dos
ramos, limites ou cenários da regra. Registrar qualificações parciais em metadados separados, sem
alterar `RuleCoverageDecision`, numeradores, denominadores ou `metrics.py`.

Fora do escopo: aprovação humana, revelação do mapa, conversão de avaliações, cálculo de métricas
semânticas, chamadas Gemini, repetição experimental ou alteração do corpus/resultados.

## Alterações do conjunto

1. R001-C2 e sua afirmação factual 003 permanecem sustentados.
2. R009-C3 e sua afirmação factual 006 permanecem sustentados.
3. O par de registros unmatched R007-C2 ↔ B02-EVAL-003-C02 passa a um match recomendado,
   codificado simetricamente nos dois lados. As ressalvas sobre automatismo e posição na lista
   permanecem explícitas.
4. A regra R007-R04 passa a indicar C2 como representação parcial dependente do match.
5. R002-C3 e R008-C1 continuam não sustentados: a conclusão da instalação é condição necessária,
   não gatilho suficiente de ativação automática.
6. Qualificações parciais ficam fora dos valores de métrica e serão validadas contra packet,
   referência e rubrica congelada em todas as 11 respostas.

## Compatibilidade metodológica

O protocolo e o README definem cobertura de regra pela presença de critério(s) associado(s), e a
implementação calcula `covered` pela lista não vazia. A v2 apenas documenta essa semântica e anota
casos parciais. Não altera a rubrica de match por núcleo conceitual/evidência, as métricas, os dados
coletados, o protocolo de avaliação individual assistida nem qualquer gabarito.

## Aceite

- A v1 e seu SHA-256 permanecem byte a byte inalterados.
- A v2 possui schema versionado, hash próprio e `supersedes_sha256` apontando à v1.
- Exatamente os seis `item_ref` indicados são revisados; a cobertura R007-R04 muda somente como
  dependência do match simétrico.
- O match R007 é um-a-um, válido em ambos os lados e não deixa C2/C02 em listas unmatched.
- A regra binária de cobertura continua baseada em lista não vazia; qualificações parciais não entram
  no payload consumido por `metrics.py`.
- R001/R009 e R002/R008 recebem tratamento lógico consistente; nenhuma exceção cria estado de
  workflow não especificado.
- Schemas e referências do conjunto são validados offline. `validate` não abre o mapa e confirma
  registro de aprovação pendente vinculado ao hash v2.
- Testes verificam as seis alterações, simetria do match, cobertura parcial, preservação da v1 e
  rejeição de aprovações/hash inconsistentes.

## Dados, segurança e plano

- Entrada apenas de artefatos locais: conjunto v1, packet cego, formulários pendentes, referências,
  rubrica e protocolo versionados.
- Não ler `research/evaluation/internal/*.blind-map.json`.
- Não escrever em B02, `executions.jsonl` ou exports operacionais.
- Gerar models/schema v2, construtor determinístico de revisão, registros pendentes v2 e teste de
  regressão; atualizar a documentação de pesquisa/backlog sem promover recomendações a aprovação.

## Evidências

## Evidências

- Implementados `TechnicalReviewSetV2`, `ConsolidatedApprovalV2`, schemas independentes, geração
  determinística v2, lineage contra v1, validação das seis exceções e qualificação parcial fora da
  métrica.
- `pytest research/tests -q`: 54 testes passaram, incluindo geração/validação v2 em workspace
  temporário, pareamento simétrico e gate que recusa abrir o mapa com aprovação pendente.
- Ruff em `research/evaluation` e `research/tests`: passou.
- `research/dataset_validation.py`: B02 válido (dev=2; evaluation=6; 2 simples, 2 complexas,
  2 problemáticas); nenhuma inferência.
- O conjunto canônico, SHA-256 e registro de aprovação v2 pendente são materializados e validados
  pelo comando offline `research.evaluation.assisted_review revise-v2` / `validate`; o hash atual
  está no sidecar `technical-review-set-v2.sha256` e no registro `consolidated-approval-v2.json`.
- Nenhuma chamada Gemini ou mapa interno foi aberto; nenhum resultado experimental original ou
  arquivo congelado foi alterado.
