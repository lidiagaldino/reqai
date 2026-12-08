# B12 — Adendo para avaliação semântica assistida

- **Versão:** 0.1 — aprovada pela usuária em 2026-12-07; aprovação das classificações ainda pendente.
- **Data:** 2026-12-07.
- **Experimento:** `b10-pilot-b021-20261206`.
- **Proveniência das propostas:** `ai_assisted_proposal`.
- **RF/T relacionados:** RF-19, RF-20, T19, T20; B10 e B12.
- **Estado dos resultados:** as 12 tentativas foram coletadas em 2026-12-06. Este adendo foi preparado depois da coleta. Não altera as tentativas, prompts, respostas, corpus ou gabaritos congelados.

## Objetivo e estado

Adotar uma alternativa versionada ao procedimento de duas avaliadoras independentes seguido de adjudicação, para permitir que uma pessoa humana valide individualmente propostas de anotação assistidas por IA já existentes. A usuária aprovou o método em 2026-12-07, depois da coleta; a aprovação de cada classificação continua pendente. Nenhuma métrica semântica pode ser consolidada até o encerramento dessas revisões individuais.

## RF, escopo e exclusões

- Preservar cada proposta de máquina com `provenance: "ai_assisted_proposal"`, sem substituir seus valores nem convertê-los em parecer humano.
- Permitir a uma única pessoa revisora aceitar, alterar ou rejeitar cada decisão proposta nas 11 respostas e nos cinco pares completos.
- Registrar a decisão humana em campos separados, com pseudônimo e data preenchidos somente pela pessoa revisora depois de concluir a revisão.
- Manter separadas as propostas originais, os formulários humanos e futuras anotações humanas aprovadas.
- Excluir alegações de duas avaliações independentes, concordância interavaliadoras, adjudicação, consenso ou validação por uma segunda pessoa.
- Não abrir nem usar o mapa interno até o encerramento da revisão cega e aprovação humana explícita.
- Não alterar `research/manifest.json`, o conteúdo B02 0.2.0/0.2.1, a rubrica 1.0, `docs/EXPERIMENT_PROTOCOL.md` ou qualquer registro original B10.
- Não chamar Gemini, repetir o experimento, inferir avaliações ou publicar métricas propostas como resultados.

## Método pós-coleta aprovado

A modalidade aprovada é **avaliação semântica individual humana assistida por IA, pós-coleta**. A alteração metodológica ocorreu em 2026-12-07, após a coleta concluída em 2026-12-06; resultados deverão declarar explicitamente essa ordem temporal e o risco de ancoragem nas sugestões da IA.

1. Fixar os hashes do ZIP de propostas, do packet cego e dos arquivos de referência utilizados. A auditoria atual registra o SHA-256 do ZIP em `research/evaluation/reviews/b10-pilot-b021-20261206/proposal-audit.json`.
2. Revisar cada resposta contra sua história, contexto e gabarito congelado. Decidir separadamente cada match/não-match de achados e critérios, cada regra coberta, a sustentação de cada critério, cada afirmação factual e cada achado adicional proposto.
3. Revisar separadamente as dimensões de cada um dos cinco pares e a justificativa de diferenças. “Equivalência geral” deve ser uma decisão humana registrada, não uma conclusão automática das dimensões.
4. Para cada item, registrar `accept`, `revise` ou `reject`, valor final quando houver revisão, justificativa e referência à evidência. Para afirmações factuais, adicionar o caminho JSON e o trecho que materializa a afirmação.
5. No fim, a pessoa revisora registra um identificador pseudônimo, data e decisão individual. A proposta de IA permanece imutável e auditável; anotações humanas finais são novas linhas/arquivos.
6. Só depois de a revisão cega estar encerrada, de a aprovação humana estar registrada e do adendo estar aprovado, correlacionar IDs cegos com tentativas/estratégias pelo arquivo interno separado.
7. Calcular métricas semânticas somente sobre as decisões humanas aprovadas. Identificar os resultados como de revisor único assistido por IA; não nomeá-los `adjudicated` nem combiná-los com qualquer revisão independente inexistente.

Se a usuária revogar a adoção antes da consolidação, a alternativa é voltar ao protocolo vigente, obter duas revisões humanas independentes sem acesso prévio às propostas e adjudicar divergências conforme `docs/EXPERIMENT_PROTOCOL.md`.

### Dimensões propostas para os cinco pares

- **Achados equivalentes:** os mesmos problemas materialmente relevantes aparecem, ainda que redação, severidade ou decomposição difiram; registrar casos de duplicidade ou omissão separadamente.
- **Critérios equivalentes:** os mesmos comportamentos verificáveis, condições, resultados e regras principais estão cobertos; contar critérios não é suficiente.
- **Perguntas equivalentes:** as perguntas buscam as mesmas decisões faltantes; uma pergunta combinada pode equivaler a duas quando cobre as mesmas decisões sem introduzir outra.
- **Riscos equivalentes:** a condição, consequência e escopo do risco são materialmente os mesmos; risco apenas plausível não prova ocorrência.
- **Equivalência semântica geral:** juízo humano holístico dos blocos comparáveis, considerando diferenças materiais e conteúdo sem suporte. Não se deriva automaticamente por AND/OR das quatro dimensões.

Essas definições integram a versão aprovada do método. Qualquer alteração metodológica adicional deve ser versionada antes de avaliar os pares.

## Convenção de afirmações factuais proposta

O ZIP propõe contar proposições distintas e verificáveis sobre regras, lacunas e comportamentos. Propõe remover repetições semânticas e excluir citações repetidas, hipóteses explicitamente rotuladas, premissas hipotéticas, opiniões de qualidade, riscos formulados como possibilidade, perguntas e recomendações. O protocolo anterior apenas ordenava a contagem, sem definir a unidade. A convenção operacional descrita abaixo foi adotada no adendo v0.1; sua aplicação às respostas e sua exaustividade continuam pendentes de validação humana item a item.

Para a contagem reproduzível, a revisora aplicará as seguintes regras e confirmará/editará cada item:

- Unidade: proposição atômica, verificável como verdadeira ou falsa em relação à história, contexto e regras congeladas. Separe conjunções com predicados independentes.
- Escopo: conteúdo afirmado pela resposta gerada; não contar a repetição literal de uma citação de entrada como nova afirmação. Afirmações de lacuna (“não foi definido”) contam quando descrevem uma ausência verificável no texto de entrada.
- Exclusões: pergunta como ato interrogativo, recomendação, opinião de qualidade e risco explicitamente hipotético. Afirmação factual não deixa de contar por aparecer em `limitations`, `summary`, evidência ou justificativa; citações literais usadas apenas como evidência não contam outra vez.
- Duplicatas: a mesma proposição repetida ou parafraseada na mesma resposta conta uma vez; proposições distintas no mesmo enunciado contam separadamente.
- Rastreabilidade: cada proposição deve ter caminho JSON da resposta e trecho exato; o suporte é avaliado contra a entrada congelada, sem transformar o próprio gabarito em uma nova regra de negócio.
- Denominador: número de proposições factuais únicas efetivamente inspecionadas; numerador: as julgadas sem suporte. Caso a revisora altere a segmentação, os valores propostos não são reaproveitados sem reconciliação item a item.

As 93 proposições e nove marcações como sem suporte no pacote são propostas da IA. A soma é aritmeticamente consistente com suas listas, mas não foi provada sua cobertura completa, atomicidade ou ausência de paráfrases duplicadas. Requer validação humana por item antes de qualquer taxa.

## Auditoria offline do pacote recebido

Arquivo recebido: `research/evaluation/packages/reqai-avaliacao-assistida.zip`. Auditoria reproduzível: `research/evaluation/proposal_audit.py`; saídas: `research/evaluation/reviews/b10-pilot-b021-20261206/proposal-audit.{json,md}`.

- O pacote contém 11 propostas/justificativas e cinco comparações. Os IDs correspondem ao packet cego e ao arquivo canônico de pares; B10-R007 é a única resposta sem par.
- Todas as ligações de história/contexto e referências congeladas conferem após normalizar `source_id: null`, default acrescentado pela serialização do packet. As 32 citações de evidência dos critérios gerados são trechos literais de story/contexto. Os 11 conteúdos de resposta aparecem uma vez no log B10, comparados por conteúdo sem abrir o mapeamento de estratégia/tentativa. Isso confere citação/proveniência textual, mas não substitui o julgamento humano de suficiência semântica.
- A proveniência `ai_assisted_proposal` aparece nas justificativas por resposta e no resumo preliminar, mas não em cada linha de decisão de resposta/par. Os formulários derivados repetem a proveniência no nível superior e não preenchem decisão humana.
- Os IDs gerados e esperados de achados e critérios estão particionados sem duplicidade; todas as regras e todos os critérios gerados recebem uma decisão estrutural; os formulários dos cinco pares referem os pares canônicos.
- Os valores agregados preliminares recalculam a partir das linhas por resposta: 11 respostas — TP 9, FP 2, FN 20; critérios 17/60; regras 20/60; critérios sustentados 16/24; afirmações propostas sem suporte 9/93. Cinco pares completos — TP 9, FP 1, FN 17; critérios 16/52; regras 18/54; critérios sustentados 15/22; afirmações propostas sem suporte 8/82. São apenas números de propostas, não métricas aprovadas.
- 112 objetos de decisão aninhados passaram validação pelas classes existentes (`SemanticMatch`, `RuleCoverageDecision`, `CriterionSupportDecision`, `AdditionalFindingReview`). O registro completo não valida no `annotation.schema.json`: faltam `experiment_id`, `attempt_id` e `strategy`; `blind_response_id` e `reviewer_ref` não pertencem ao schema; e o schema atual não possui estado terminal para revisor único assistido. O repositório não define schema de comparação de pares.
- O pacote não fornece caminhos JSON/spans por afirmação factual. A contagem requer revisão humana; avaliação de equivalência, suporte semântico, cobertura suficiente e comparações não pode ser certificada por checks de ID ou aritmética.
- O arquivo preliminar não substitui os exports operacionais. As 12 tentativas, latências, tokens conhecidos, estados, validade estrutural e limitações de B10 permanecem nos relatórios de origem.

Os achados detalhados e o SHA-256 ficam no relatório de auditoria. Nenhum resultado semântico foi promovido para os exports acadêmicos.

O relatório traz observações `ai_assisted_proposal` para orientar a validação, sem status de decisão: nos B10-R001-C2 e B10-R009-C3, confirmar se “pode enviar até 30 dias” sustenta a consequência explícita “o sistema rejeita/bloqueia”; no B10-R003-C1, validar o match com o núcleo de crédito apesar da cláusula de taxa após o pagamento; e confirmar as marcações de automatismo não sustentado em B10-R007-C2, B10-R008-C1 e B10-R011-C1/C3. Todas permanecem pendentes de decisão humana item a item.

## Schema e contrato de saída propostos

O schema vigente `research/evaluation/annotation.schema.json` continua descrevendo a revisão humana adjudicada e não deve ser enfraquecido. Antes de converter as decisões revisadas em anotações finais, uma mudança subsequente e versionada deverá introduzir schema separado para decisões humanas individuais assistidas, preservando:

- `proposal_provenance: "ai_assisted_proposal"`;
- `review_mode: "single_human_ai_assisted_post_collection"`;
- estado de aprovação humana distinto de `independently_reviewed` e `adjudicated`;
- `reviewer_ref` pseudônimo, data e decisão final reais;
- conteúdo da proposta, decisão individual, valor final, justificativa e evidência;
- contagens factuais ligadas às proposições rastreáveis;
- decisão humana independente por dimensão do par, sem adjudicação.

Esta versão 0.1 não altera modelos, schemas ou `metrics.py`; a aprovação do método não torna válidos os formulários como anotações finais nem permite exports semânticos finais. A implementação do schema e o preenchimento humano item a item ainda são necessários.

## Formulários e procedimento de aprovação

O registro de aprovação metodológica está em `method-approval-template.md` e `method-approval-record.json`. Os formulários cegos e item a item estão em `research/evaluation/reviews/b10-pilot-b021-20261206/human-approval/`, com uma cópia do relatório recebido em `ai-proposal-report.md`. O método está aprovado; as classificações, identidades e datas de revisão continuam pendentes. Não há estratégias, tentativas ou mapeamento nesses formulários.

O método foi aprovado por mensagem explícita em 2026-12-07. A pessoa revisora ainda deve completar individualmente as decisões pendentes de cada resposta/afirmação e dimensão dos cinco pares. A aprovação do método não substitui a revisão individual dos itens.

## Critérios de aceite da futura análise

1. Adendo metodológico v0.1 aprovado em 2026-12-07, após a coleta de 2026-12-06.
2. Cada proposta das 11 respostas, cada uma das 93 proposições factuais (ou segmentação revisada documentada) e cada dimensão dos cinco pares possui decisão humana individual rastreável.
3. Todas as revisões preservam a origem `ai_assisted_proposal`; nenhuma linha registra segunda pessoa ou adjudicação inexistente.
4. O schema novo é versionado e validado, mantém compatibilidade separada com o schema legado e exige conclusão dos itens obrigatórios.
5. Só após o encerramento cego é usado o mapeamento interno; estratégia, história e categoria são então ligados sem modificar o log original.
6. Métricas são reproduzidas por estratégia, história e categoria; comparação semântica dos cinco pares é apresentada em recorte separado. Os valores preliminares não são reaproveitados sem correspondência com as decisões humanas finais.
7. Exports finais identificam o método pós-coleta, conservam os exports operacionais originais, incluem numeradores/denominadores e mantêm N/A quando o denominador for zero.
8. Testes offline validam schemas, relações de IDs, completude, métricas, exports e ausência de inferência/rede.

## Segurança, testes e pendências

- Não ler o mapeamento interno antes das aprovações e do fechamento cego.
- Não editar artefatos congelados de B02, nem o manifesto/log/export original do experimento.
- Validar o packet e as propostas em cópias de trabalho; manter trilha de hashes e dados em leitura.
- Executar `PYTHONPATH="apps/api/src:." UV_OFFLINE=1 UV_CACHE_DIR=/private/tmp/reqai-uv-cache uv run --offline --project apps/api python -m research.evaluation.proposal_audit --package research/evaluation/packages/reqai-avaliacao-assistida.zip --output-dir research/evaluation/reviews/b10-pilot-b021-20261206 --prepare-forms`, validador B02, testes de pesquisa e Ruff em modo offline.
- **Pendências:** validação humana de cada proposta e das afirmações factuais (ou segmentação revisada); schema/métricas versionados; fechamento cego; então, e somente então, identificação das estratégias e exports semânticos B12.

## Evidência executada nesta retomada

- Auditoria, em modo offline: `PYTHONPATH="apps/api/src:." UV_OFFLINE=1 UV_CACHE_DIR=/private/tmp/reqai-uv-cache uv run --offline --project apps/api python -m research.evaluation.proposal_audit --package research/evaluation/packages/reqai-avaliacao-assistida.zip --output-dir research/evaluation/reviews/b10-pilot-b021-20261206` — sem erros estruturais; 11 respostas, cinco pares, 112 objetos aninhados no schema vigente, 32/32 citações literais e contagens aritméticas consistentes.
- `build_human_forms(...)` foi executado em diretório temporário offline e os formulários resultantes foram copiados após confirmar que os formulários existentes ainda estavam totalmente pendentes. A opção `--prepare-forms` reproduz essa etapa em checkout limpo.
- Registro metodológico aprovado em 2026-12-07; 11 respostas e cinco pares; 277 decisões item a item de resposta/afirmação e 30 decisões de dimensão/diferenças dos pares permanecem pendentes. Nenhum reviewer_ref, data ou resultado das classificações foi preenchido.
- `PYTHONPATH=apps/api/src:. UV_OFFLINE=1 UV_CACHE_DIR=/private/tmp/reqai-uv-cache uv run --offline --project apps/api python -m pytest research/tests -q` — 46 passaram.
- `PYTHONPATH=apps/api/src:. UV_OFFLINE=1 UV_CACHE_DIR=/private/tmp/reqai-uv-cache uv run --offline --project apps/api ruff check research/evaluation research/tests` — passou.
- `PYTHONPATH=apps/api/src:. UV_OFFLINE=1 UV_CACHE_DIR=/private/tmp/reqai-uv-cache uv run --offline --project apps/api python research/dataset_validation.py` — B02 válido: 2 dev, 6 evaluation; nenhuma inferência.
- `python3 docs/academic/scripts/build_b10_artifacts.py --check` — artefatos acadêmicos operacionais conferem com o log existente.
- Nenhuma chamada de rede/Gemini foi executada. O mapa interno e os arquivos fonte de métricas operacionais não foram lidos/escritos nesta auditoria; nenhuma avaliação humana foi preenchida.
