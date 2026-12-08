# B02 — Protocolo de anotação e revisão humana

**Versão 1.1 | metodologia experimental 2.1**

## Estado deste corpus

As oito amostras são sintéticas. O conteúdo dos gabaritos é o aprovado como versão 0.2.0 e foi elaborado com assistência de IA; `revision_provenance` permanece `ai_assisted_proposal`, e `rubric_version` é 1.0. A revisora humana aprovou as oito referências em 2026-12-06; seu identificador no corpus é o pseudônimo `reviewer-01`. O pacote de metadados/metodologia foi versionado como 0.2.1 e congelado. Nenhum nome pessoal é mantido nos registros. A aprovação humana não altera a proveniência assistida e não é inferência do sistema avaliado. As aprovações da versão 0.1.4 continuam invalidadas.

Nenhuma chamada à Gemini, ao fake provider ou a outro modelo pode ser usada nesta etapa para criar, ajustar ou desempatar o gabarito. Não use as seis amostras de avaliação como exemplos de prompt. Os dois exemplos de `datasets/dev.jsonl` são reservados ao desenvolvimento few-shot; sua redação e seus domínios são separados dos exemplos de avaliação.

## Papéis e preparação

1. A responsável pelo corpus mantém texto, contexto, regras explícitas, versão do conteúdo e hashes em `research/manifest.json`.
2. Uma revisora humana recebe os textos, o snapshot de rubrica e este protocolo. Ela verifica todas as oito referências e registra a decisão por item usando um identificador pseudônimo e a data da revisão.
3. A revisão confere regras explícitas, problemas, severidade, citações, lacunas, critérios Dado/Quando/Então, hipóteses, riscos, perguntas e as cinco dimensões da rubrica. A assistência de IA na elaboração deve permanecer declarada; ela não substitui a decisão humana.
4. Os exemplos dev também são revisados antes de serem usados em prompt. Registre a ausência de avaliadoras independentes; não declare revisão dupla, concordância ou adjudicação.

Use referência pseudônima, sem dados pessoais no corpus. Para a revisão individual atual, `reviewer-01` identifica a revisora que aprovou todas as amostras; não mantenha uma tabela de correspondência com o nome pessoal no repositório. Registros independentes podem ficar em arquivo de trabalho separado, mas não se presume que existam neste modo.

## Rubrica e regras de anotação

- Leia história e contexto juntos. Uma regra contextual explícita pode sanar uma lacuna da história; não marque como omissão algo já definido no contexto.
- Use uma categoria principal por achado: `AMBIGUITY`, `VAGUENESS`, `OMISSION`, `INCONSISTENCY`, `UNTESTABLE` ou `NON_ATOMIC`. Não duplique um único problema sob várias categorias.
- `LOW`, `MEDIUM` e `HIGH` representam, respectivamente, impacto local pequeno, impacto relevante com alternativa, e possibilidade de implementação materialmente incorreta. A justificativa registra o efeito esperado, sem alegar que ele ocorreu.
- Evidência precisa ser uma substring literal de `title`, `story`, `context` ou regra confirmada identificada pelo ID. Lacuna sem trecho citável usa `evidence: []` e descreve o que falta em `missing_information`.
- `expected_rules` registra decisões explícitas e suas fontes. Não transforma hipótese em regra de negócio.
- Critérios BDD devem ser observáveis. Marque `EXPLICIT` somente se os resultados estiverem sustentados; use `INFERRED` ou `SUGGESTED` e declare hipóteses quando for necessário propor um comportamento.
- Riscos são possibilidades condicionais, não vulnerabilidades, defeitos ou probabilidades comprovadas. Faça a relação com achados quando aplicável; uma lista vazia é válida.
- Perguntas pedem decisão faltante ou resolvem divergência e referenciam os IDs de achados correspondentes.
- Avalie `CLARITY`, `COMPLETENESS`, `CONSISTENCY`, `TESTABILITY` e `ATOMICITY` separadamente, cada qual uma vez, em escala ordinal de 1 a 5. Use `null` somente quando não há base para avaliar e justifique. Não calcule score geral.

Para B02 versão 0.2.0, use exclusivamente o snapshot `quality-rubric-v1.md`
com `rubric_version: "1.0"`. A nota avalia a história junto ao contexto. Não
reduza scores por erro de evidência, critério ausente ou outra falha do próprio
gabarito; registre esses pontos separadamente para revisão.

As alterações têm `revision_provenance: "ai_assisted_proposal"`. A aprovação
por uma revisora humana é registrada separadamente e não transforma a
proveniência em manual. Este modo não produz anotação independente, medida de
concordância entre avaliadoras ou adjudicação. Registre essa limitação no
manifesto e no relatório acadêmico.

## Revisão e divergências

Na modalidade de revisora única não há comparação interavaliadoras. Se a
revisora registrar uma dúvida ou divergência interpretativa, mantenha-a como
limitação/questão aberta; não invente resolução ou adjudicação. O modo
multiavaliadora pode ser usado em outra rodada, mas seus registros devem ser
separados e só registrados se realmente ocorrerem.

Quando houver revisão multiavaliadora real, resolva cada divergência:

1. Volte ao texto congelado e à definição do contrato/rubrica relevante.
2. Registre as duas interpretações e as citações que cada uma considera suficientes.
3. Se persistir, uma terceira pessoa adjudica e registra decisão, justificativa e referência de auditoria.
4. A terceira integrante registra a adjudicação depois de comparar as leituras. Se não houver acordo, preserve a divergência como aberta; não escolha por maioria implícita nem apague a interpretação minoritária.
5. Se a divergência revelar texto realmente ambíguo, não fabrique uma única resposta correta: mantenha o problema como achado e anote as leituras plausíveis.

Para o modo individual, `review` registra `mode: "single_human_ai_assisted"`, `reviewer_ref`, `reviewed_on`, `decision: "approved"`, `status` e `divergence_assessment: "not_assessed_single_reviewer"`. `divergence_refs` fica vazio e não significa divergências resolvidas. Não preencha adjudicadora nem referências de outras avaliadoras. Os estados válidos deste modo são `pending_human_review`, `approved` e `frozen`. Não retenha aprovações de versão anterior quando o conteúdo do gabarito mudar.

## Congelamento e alterações

O corpus pode ser aprovado depois que a revisora conferir todas as referências e registrar a decisão em cada uma. A aprovação não congela o corpus. Para congelar: (1) confirme o pseudônimo, a data, a decisão de aprovação e a modalidade em todos os oito itens; (2) registre explicitamente `not_assessed_single_reviewer`, sem adjudicação ou alegação de concordância; (3) altere os oito estados para `frozen` e o manifesto para `frozen`; (4) incremente a versão do pacote e mantenha `gold_content_version` para identificar o conteúdo aprovado; (5) recalcule todos os hashes e execute o validador/testes; (6) revise o diff semântico para confirmar que nenhuma história ou campo de gabarito mudou.

O manifesto não hasheia a si próprio. Para recalcular os artefatos já listados, depois de editar referências/status/schema/documentação e antes da validação, execute na raiz do repositório:

```sh
uv run --project apps/api python -c 'import hashlib,json; from pathlib import Path; root=Path("research"); p=root/"manifest.json"; m=json.loads(p.read_text()); m["sha256"]={rel:hashlib.sha256((root/rel).read_bytes()).hexdigest() for rel in m["sha256"]}; p.write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n")'
uv run --project apps/api python research/dataset_validation.py
```

O comando apenas recalcula hashes; a pessoa responsável deve editar explicitamente `version`, `created_on` e estados de revisão depois das aprovações. Sempre aumente `version` se qualquer artefato protegido por hash mudar, inclusive os metadados de revisão dentro de `references.jsonl`. Mudanças posteriores ao congelamento criam nova versão; não reescreva resultados de uma versão já executada.

Antes de B08/B10, confirme que dev e avaliação continuam separados, revise a política de dados e termos da Gemini, confirme o modelo/limites e obtenha autorização de chamadas. B02 não autoriza inferência real nem define resultados do experimento.

## Achados adicionais em avaliações futuras

Use o protocolo da seção “Achados adicionais fora do gabarito estrito” em
`docs/EXPERIMENT_PROTOCOL.md`. Achados gerados sem equivalência ao gabarito
congelado permanecem não pareados e FP nas métricas estritas. Registre a
avaliação suplementar em `additional_finding_reviews`, separada do pareamento
estrito. Duas revisoras avaliam cada item, e uma terceira adjudica se o achado
é adicional válido, não sustentado ou duplicata. Exija evidência literal e
justificativa. Só o relatório complementar conta achados adicionais aceitos;
não reescreva a referência congelada nem os numeradores estritos.
