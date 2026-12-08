# B02 — Revisão humana individual e freeze
- Status: validada e congelada
- RF/T/S relacionados: RF-19, RF-20, T19 e T20
- Objetivo e contexto: permitir revisão pré-experimental individual, adequada
  ao caráter exploratório do projeto, com elaboração de gabaritos assistida
  por IA e aprovação humana registrada antes do freeze.
- Dentro do escopo: versionar o protocolo, suportar a modalidade nos modelos,
  schemas e validador, registrar aprovação pseudônima da usuária para as oito
  referências sem guardar seu nome, declarar limitações de avaliadora única,
  congelar os metadados e atualizar manifesto/hashes/rastreabilidade.
- Fora do escopo: alterar histórias, regras, scores ou gabaritos; criar
  concordância entre avaliadoras ou adjudicação; inferir com Gemini; alterar
  o protocolo de avaliação das saídas do modelo em B08.
- Dependências e decisões pendentes: nenhuma. A aprovação explícita e a
  autorização para freeze foram fornecidas pela usuária; atribuir pseudônimo
  está autorizado.

## Aceite
- Dado que uma revisora humana individual aprove a versão de conteúdo 0.2.0
  usando rubrica 1.0, quando a aprovação for registrada, então todas as oito
  referências guardam o mesmo pseudônimo, data, decisão e modalidade.
- Dado o modo individual, quando o validador inspecionar divergências, então
  declara que não houve avaliação interavaliadoras/adjudicação e não as
  apresenta como resolvidas.
- Dado o conteúdo das histórias e gabaritos, quando ocorrer o freeze, então
  seus textos e conteúdo anotado permanecem idênticos à versão aprovada 0.2.0.
- Dado o pacote congelado, quando validar, então manifesto, schemas,
  protocolos e hashes correspondem à versão metodológica 0.2.1, com conteúdo
  de referência 0.2.0 e proveniência `ai_assisted_proposal`.
- Dada a suíte do research, quando executada via `uv`, então validador e
  testes aceitam o modo individual e rejeitam aprovação ou freeze sem revisor,
  data, decisão e limitação metodológica explícitos.

## Contrato e dados
Atualizar `HumanReview`, `DatasetManifest`, schema de referência, JSONL de
referências, manifesto, `docs/EXPERIMENT_PROTOCOL.md`, protocolo de anotação,
`DATASET_REVIEW.md`, README e backlog. Hashear o protocolo experimental e o
registro de revisão junto aos artefatos B02 existentes.

## Segurança e privacidade
Usar apenas o pseudônimo `reviewer-01`; não persistir o nome da revisora. Nenhum
conteúdo vai para provedor externo. `revision_provenance` permanece
`ai_assisted_proposal`; nenhum adjudicador é registrado.

## Plano
1. Atualizar os testes para a modalidade individual e seus invariantes.
2. Atualizar modelos Pydantic, schemas e protocolo 2.1/1.1.
3. Registrar somente a aprovação expressa fornecida e freeze das oito refs.
4. Versionar o pacote, atualizar hashes e documentação de limitações.
5. Executar validador, testes de pesquisa e Ruff via `uv`.

## Evidências
- Pacote 0.2.1 com conteúdo de referência 0.2.0; rubrica 1.0; oito estados
  `frozen`; pseudônimo `reviewer-01`; sem adjudicação declarada.
- `uv run --project apps/api python research/dataset_validation.py`: passou,
  2 dev e 6 evaluation, distribuição 2/2/2.
- `uv run --project apps/api python -m pytest research/tests -q --tb=short`:
  38 testes passaram.
- `uv run --project apps/api python -m ruff check research/experiments
  research/evaluation research/tests research/dataset_validation.py`: passou.
- O validador confirmou digest semântico de gabaritos e hashes de histórias
  iguais aos da versão aprovada. Nenhuma chamada Gemini foi feita.
