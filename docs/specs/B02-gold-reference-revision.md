# B02 — Revisão assistida dos gabaritos
- Status: proposta de revisão assistida por IA; aguarda revisão humana
- RF/T/S relacionados: RF-19, RF-20, T19 e T20
- Objetivo e contexto: revisar os oito gabaritos B02 conforme rubrica oficial,
  preservar histórias e partição, registrar sugestões de revisão assistida por
  IA e impedir uso experimental até aprovação humana e congelamento futuros.
- Dentro do escopo: versionar corpus/rubrica, corrigir referências e revisão
  assistida, hash do rubric versionado, validador/testes, protocolo de
  adicional semântico e documentação de pesquisa.
- Fora do escopo: editar histórias ou distribuição, registrar aprovação
  humana, congelar o corpus, chamar Gemini, executar inferência de pesquisa ou
  alterar métricas estritas de B08. Os testes automatizados podem exercitar o
  provider fake determinístico sem usar seus resultados como pesquisa.
- Dependências e decisões pendentes: revisão individual das três integrantes;
  adjudicação humana de divergências materiais; aprovar os gabaritos antes de
  qualquer congelamento. Versão proposta 0.2.0, com rubrica B02 1.0.

## Aceite
- Dado o pedido, quando os gabaritos forem atualizados, então os oito textos e
  sua distribuição permanecem idênticos e cada referência registra
  ai_assisted_proposal com review.status pending_human_review.
- Dado o protocolo oficial, quando pontuar a qualidade do requisito, então
  notas seguem a rubrica versionada; pendências do gabarito ficam separadas e
  não reduzem as notas do requisito.
- Dado o manifesto, quando validar o corpus, então a integridade da rubrica
  1.0 e a proveniência das revisões são verificadas pelo modelo/validador.
- Dada uma análise futura, quando surgir achado adicional semanticamente
  válido, então ele permanece FP no cálculo estrito do gabarito congelado e
  pode ser reportado separadamente somente após adjudicação.
- Dado o pedido atual, quando a entrega terminar, então não há aprovação
  humana inventada, congelamento, inferência Gemini ou execução de pesquisa.

## Contrato e dados
Atualiza research/annotations/references.jsonl, reference.schema.json,
quality-rubric-v1.md, manifest.json, dataset_validation.py e testes B02.
Atualiza o protocolo B08 para manter achados suplementares fora das métricas
estritas.

## Segurança e privacidade
Somente fixtures sintéticas; nenhum conteúdo é enviado a provedor. Anotações
propostas ficam com status pendente e preservam a declaração de ausência de
inferência experimental.

## Plano
1. Versionar rubrica e ajustar modelos/schema e testes de integridade.
2. Atualizar as referências com cenários, riscos, perguntas e scores por caso.
3. Invalidar revisões anteriores e marcar proveniência assistida por IA.
4. Atualizar manifesto/hashes e documentação de análise suplementar.
5. Executar validador e suíte de pesquisa pelo ambiente uv.

## Evidência obtida
- `uv run --project apps/api python research/dataset_validation.py`: passou;
  2 dev, 6 evaluation, distribuição 2/2/2; nenhuma inferência de pesquisa.
- `uv run --project apps/api python -m pytest research/tests -q --tb=short`:
  35 testes passaram.
- `uv run --project apps/api python -m ruff check research/experiments
  research/evaluation research/tests research/dataset_validation.py`: passou.
- Aprovação humana das três integrantes, resolução de divergências e
  congelamento permanecem pendentes.
- A suíte contém somente saídas fake determinísticas para validar o executor;
  nenhuma foi usada no corpus ou nas métricas.
