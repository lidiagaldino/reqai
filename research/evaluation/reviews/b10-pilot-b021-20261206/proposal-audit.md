# Auditoria offline das propostas de avaliação B10

Experimento: `b10-pilot-b021-20261206`
Status mecânico: **mechanically_consistent_proposals**
Proveniência: `ai_assisted_proposal`; resultados semânticos oficiais: **não**.
SHA-256 do ZIP: `586ae29660dcc6bf17d42332c5e65a6fd95a0b4def2853b8dff8d66b0edfffe4`

## Checagens quantitativas e de identidade

- Respostas cegas / propostas / justificativas: 11 / 11 / 11
- Pares completos cegos / propostas: 5 / 5
- Respostas nos pares completos: 10; sem par: B10-R007
- Afirmações factuais listadas: 93; propostas como sem suporte: 9
- Decisões estruturadas aninhadas validadas contra os modelos existentes: 112
- Vínculo de história/contexto e referência congelada: pass / pass
- Evidências literais dos critérios gerados: 32/32
- Respostas do packet localizadas uma única vez por conteúdo no log original (sem consultar estratégia/tentativa): True

## Recálculo das métricas propostas

Os numeradores/denominadores abaixo são exclusivamente uma checagem aritmética do arquivo de propostas; não são resultados aprovados.

| Recorte | TP | FP | FN | critérios pareados/esperados | regras cobertas/esperadas | critérios sustentados/gerados | afirmações sem suporte/listadas |
|---|---:|---:|---:|---:|---:|---:|---:|
| 11 respostas | 9 | 2 | 20 | 17/60 | 20/60 | 16/24 | 9/93 |
| 5 pares completos | 9 | 1 | 17 | 16/52 | 18/54 | 15/22 | 8/82 |

## Schema vigente e limites

- Pareamentos, sustentação, cobertura, equivalência dos pares e suporte factual continuam sendo propostas assistidas por IA; checagens mecânicas não provam sua correção semântica.
- O schema EvaluationAnnotation vigente não representa o pacote como anotação final: experiment_id, attempt_id e strategy estão ausentes por desenho; blind_response_id/reviewer_ref são campos extras; o enum review_status não prevê revisão humana individual assistida por IA.
- O repositório não possui schema para o formulário proposto de comparação de pares.
- A proveniência aparece nas justificativas por resposta e nas métricas preliminares; os registros de decisão de resposta e par não têm campo próprio. Os formulários derivados acrescentam provenance: ai_assisted_proposal e mantêm status humano pendente.
- O protocolo manda contar afirmações factuais, mas não define a unidade. O pacote lista 93 afirmações (9 propostas como sem suporte), sem caminhos JSON ou spans de origem que demonstrem segmentação exaustiva e reproduzível.
- As dimensões dos pares e a equivalência geral são campos propostos; o protocolo atual não define schema de revisão humana nem regra de agregação para equivalência geral.
- A comparação das referências normaliza defaults nulos de serialização; alguns objetos de evidência no packet cego contêm source_id: null que não aparece no registro congelado original.

## Erros estruturais

Nenhum erro de identidade/partição/contagem aritmética foi encontrado.

## Pontos para validação humana item a item

Estas são observações assistidas para orientar a leitura; não são correções aprovadas nem decisões humanas.

- `B10-R001-C2` — O critério afirma rejeição pelo sistema após 30 dias; o contexto diz que a solicitação pode ser enviada até 30 dias. Confirmar se a consequência de rejeitar está implicada ou é uma decisão de comportamento adicional.
- `B10-R009-C3` — O critério afirma rejeição/bloqueio do sistema após 30 dias com base na mesma formulação de prazo máximo. Confirmar a consequência, separadamente do prazo em si.
- `B10-R003-C1` — A proposta pareia o critério com B02-EVAL-002-C02 (crédito exato), mas o mesmo critério também exibe a taxa após o pagamento; a proposta marca a sustentação como falsa. Validar se o núcleo ainda satisfaz o match sem apagar o detalhe não sustentado.
- `B10-R007-C2` — O critério insere automaticamente a pessoa na lista; o texto congelado diz que ela pode entrar, sem fixar o gatilho automático. A proposta marca o critério como não sustentado.
- `B10-R008-C1` — O critério ativa automaticamente a unidade ao processar status de instalação; a regra congelada só condiciona a ativação à instalação concluída. A proposta marca o critério como não sustentado.
- `B10-R011-C1/C3` — C1 adiciona indisponibilidade global após empréstimo e C3 especifica mensagem de indisponibilidade; o contexto só exige revalidar a disponibilidade. A proposta marca ambos como não sustentados.

## Métricas operacionais

Permanecem nos exports originais do experimento e não foram recalculadas ou substituídas por estas propostas.

## Próximo gate

O adendo metodológico pós-coleta foi aprovado. Ainda falta validação humana individual das decisões propostas; nenhuma comparação semântica ou métrica é oficial e o mapeamento interno não deve ser aberto.

## Aditivo de implementação B12 — 2026-12-07

Este aditivo registra trabalho posterior sem alterar a auditoria mecânica original, as propostas do
ZIP, as formas humanas, o corpus, o gabarito ou o log experimental.

- O adendo B12 v0.1 aprovou revisão humana individual assistida por IA após a coleta e definiu a
  unidade factual atômica. Isso corrige o limite temporal descrito acima: a convenção passou a existir,
  mas sua aplicação às 93 linhas continua sem comprovação de atomicidade/exaustividade.
- A spec B12 tooling v1.0 implementou schemas separados para formulários de resposta, pares,
  aprovação consolidada, conjunto cego e anotações consumidas pelo avaliador. O schema legado não foi
  alterado.
- Os 11 formulários, cinco pares e 307 valores originais foram comparados com a versão técnica cega;
  os IDs, partições um-a-um, regras, tipos, proveniência e referências são validados offline. Os
  formulários originais permanecem `pending_human_validation`.
- A pedido da usuária, o procedimento de aprovação pode registrar uma decisão humana consolidada para
  o conjunto inteiro pelo SHA-256 `eeceeb84bdc50e39f2f3bd841d9907bcfde9efa326df10f2b9a46bdde4fa0979`,
  com exceções individualizadas. Esta mudança procedimental ocorreu após a coleta. O registro continua
  pendente e sem identidade, data, exceções ou aprovação humana de classificações.
- `controversial-points.md` apresenta as sete áreas solicitadas com história/contexto e resposta Gemini
  completos, e acrescenta R002-C3 porque compartilha a hipótese de ativação automática. O documento
  `factual-claims-audit.md` descreve a convenção, exemplos de itens compostos e inventário sem converter
  as contagens em métricas.
- O comando offline `assisted_review validate` retorna 11 respostas, cinco pares, 307 decisões, hash
  conferido e `map_opened: false`. O teste usa somente um mapa sintético temporário para verificar a
  conversão; não abre o mapeamento real.

Assim, as frases acima sobre ausência de schema descrevem a auditoria inicial e não o estado atual. A
aprovação humana das classificações permanece pendente; nenhuma métrica semântica foi calculada e o
mapeamento real segue fechado.

## Aditivo de revisão das decisões v2 — 2026-12-07

A usuária solicitou uma revisão posterior da proposta técnica, sem aprovar ainda o conjunto completo.
O arquivo v1 e seu hash permanecem preservados. A v2 tem SHA-256
`2dc50b94f66ed1be0ea14b3e2719f1f1d66b0fdbb1a5f46b2177806a282c35a8` e segue
`pending_human_approval`.

- R001-C2 e a afirmação 003, assim como R009-C3 e a afirmação 006, voltam a ser recomendadas como
  sustentadas: o limite de 30 dias torna o envio posterior fora da regra; a rejeição genérica não é
  tratada como estado formal adicional.
- R007-C2 é pareado a B02-EVAL-003-C02 com dois registros simétricos. As ressalvas sobre inserção
  automática e posição na lista continuam explícitas. A regra R007-R04 recebe C1/C2 como representação
  parcial; a recusa quando a lista está cheia não está representada.
- R002-C3 e R008-C1 continuam não sustentados: a conclusão da instalação é condição necessária, não
  gatilho suficiente de ativação automática.
- As 11 qualificações parciais ficam em metadados próprios. A regra binária vigente continua contando
  presença de critério associado, sem alegar cobertura integral de ramos/cenários e sem alteração de
  `metrics.py`.
- A validação v2 confirmou 11 respostas, cinco pares, 307 IDs, schemas válidos e hash consistente;
  `map_opened: false`. Testes offline: 54 passaram, Ruff passou e o dataset B02 validou sem inferência.

O registro ativo de aprovação é `consolidated-approval-v2.json`; identidade, data, decisão e exceções
continuam vazias. A aprovação consolidada explícita da usuária ainda é necessária antes de abrir o
mapa, converter formulários ou calcular métricas semânticas.
