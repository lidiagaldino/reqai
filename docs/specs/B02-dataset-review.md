# B02 — Revisão documental do dataset e dos gabaritos
- Status: proposta documental
- RF/T/S relacionados: RF-19, T19 e T20; dependência de pesquisa B02/B08
- Objetivo e contexto: registrar, por história, o texto e contexto originais, a
  classificação atual, as anotações esperadas, suas justificativas e campos
  para uma nova rodada de revisão pelas três integrantes.
- Dentro do escopo: criar research/DATASET_REVIEW.md; apontar possíveis
  inconsistências sem corrigir os artefatos de B02; explicar revisão,
  congelamento e atualização do manifesto/hashes.
- Fora do escopo: alterar datasets, referências, schemas, protocolo ou
  manifesto; registrar aprovações; congelar corpus; executar fake/Gemini ou
  experimento; editar prompts ou calcular métricas.
- Dependências e decisões pendentes: integrantes devem revisar individualmente
  e resolver divergências antes de qualquer aprovação/congelamento; confirmar
  como versionar a rubrica de AI_ENGINE_SPEC, que não consta no conjunto atual
  de arquivos hasheados pelo manifesto.

## Aceite
- Dadas as oito amostras B02, quando a revisão for consultada, então cada item
  mostra texto, contexto, classe, regras, problemas/lacunas, critérios, riscos,
  perguntas e justificativas disponíveis no gabarito.
- Dado o estado atual, quando forem apontadas divergências, então o documento
  as identifica como candidatas à revisão humana e não altera os dados fonte.
- Dada uma futura revisão, quando houver divergências, então há campos para as
  três integrantes, evidência, resolução e aprovação final.
- Dado o pedido atual, quando o trabalho terminar, então não há inferência,
  aprovação humana simulada ou congelamento do dataset.

## Contrato e dados
Documento novo em research/DATASET_REVIEW.md. Artefatos fonte: datasets JSONL,
annotations/references.jsonl, annotation-protocol.md, manifest.json,
docs/EXPERIMENT_PROTOCOL.md e docs/AI_ENGINE_SPEC.md.

## Segurança e privacidade
Usar somente dados sintéticos já versionados; não enviar conteúdo a provedores.
Manter pseudônimos e deixar campos de revisão/aprovação novos em branco.

## Plano
1. Comparar histórias e gabaritos com schemas, protocolo e requisitos B02.
2. Registrar candidatos a inconsistência para decisão humana, sem editar fontes.
3. Documentar o procedimento futuro de aprovação, versionamento, hashes e
   congelamento, deixando claro que ele não será executado nesta tarefa.

## Evidências
Inspeção documental e cálculo local dos seis SHA-256 declarados no manifesto.
O validador Python não pôde ser executado porque pydantic não está instalado
no Python disponível. Nenhum teste, inferência ou congelamento foi executado.
