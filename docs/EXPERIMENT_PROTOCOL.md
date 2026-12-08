# ReqAI — Protocolo experimental reduzido

**Versão 2.1 | 06/12/2026 | Projeto de disciplina**

## 1. Perguntas e desenho
RQ1: quais problemas o modelo identifica corretamente? RQ2: critérios são corretos, completos e testáveis? RQ3: few-shot melhora resultados frente a zero-shot? Comparação de modelos, estudo humano de tempo/SUS e pipeline multi-etapas são futuros. Hipótese exploratória: few-shot pode melhorar F1 e cobertura; não assumir resultado.

## 2. Dataset e gabarito
Proposta: 2 histórias dev para exemplos; 6 histórias de teste (2 claras, 2 complexas, 2 problemáticas), sintéticas em português. Como o projeto é um estudo acadêmico exploratório, a revisão pré-experimental B02 pode ser feita por uma única revisora humana. Os gabaritos podem ter elaboração assistida por IA, desde que isso seja registrado como proveniência, a revisora confira todas as referências contra os textos e a rubrica versionada, e sua aprovação pseudônima, data e decisão sejam registradas por item. Não alegar revisão independente, concordância entre avaliadoras ou adjudicação; declarar ausência de confiabilidade interavaliadoras como limitação. Se a revisora pedir uma correção, crie nova versão e solicite nova aprovação; não altere gabaritos congelados. Este modo vale para aprovação pré-experimental B02; avaliação das saídas do sistema em B08 e adjudicação suplementar continuam seguindo seus próprios protocolos. Não incluir exemplos do teste no prompt. Arquivos JSONL com id, category, story, context, expected_issues, expected_rules, expected_criteria; hashes no manifesto.

Os artefatos de B02 ficam em `research/datasets/` e `research/annotations/`; o protocolo de revisão, os schemas e o manifesto estão junto deles. O pacote congelado é 0.2.1 e preserva o conteúdo dos gabaritos aprovado como 0.2.0, com rubrica 1.0. A aprovação única está registrada pelo pseudônimo `reviewer-01`; a proveniência permanece `ai_assisted_proposal`. A ausência de revisão independente, concordância interavaliadoras e adjudicação é uma limitação metodológica explícita. O protocolo de anotação descreve a revisão registrada e o procedimento de freeze. Nenhuma inferência Gemini foi executada; antes de qualquer chamada, permanecem obrigatórias as autorizações e verificações da seção 3.

## 3. Execução
Um modelo Gemini, com `gemini-3.5-flash-lite` como padrão técnico atual configurável; E1/E2, uma execução por história/estratégia, 12 análises planejadas. Mais chamadas de desenvolvimento e demo são separadas. Mesma configuração e schema, ordem registrada, sem retry automático. CLI `research/run.py --dataset ... --strategy ... --model ... --max-calls ...`; `evaluate.py` lê resultados e anotações. Nomes propostos. Antes da execução: confirmar acesso e limites efetivos do projeto, revisar termos/política de dados e aprovar limite de chamadas/tokens; tier gratuito não dispensa quota nem autorização institucional. Se limite insuficiente, reduzir amostra de forma pré-registrada e manter pares; reportar alterações. Sem chave, executar fake apenas para validar executor; não tratar como resultado de IA.

## 4. Avaliação
Correspondência manual um-para-um entre achados e gabarito por conceito e evidência; duplicata não conta TP adicional. TP, FP, FN, precisão=TP/(TP+FP), recall=TP/(TP+FN), F1=2PR/(P+R). Denominador zero → N/A e reportar. Reportar microagregação e resultados por história. Cobertura = regras de referência cobertas/total; correção = critérios sustentados ou explicitamente marcados como hipótese/total (reportar hipóteses separadamente); validade BDD = cenários com estrutura válida/total; não alegar parsing Gherkin se não executado. Alucinação = afirmações apresentadas como fato sem suporte/afirmações factuais avaliadas. Avaliar equivalência semântica manualmente, não somente similaridade textual. Medir latência, tokens, falhas e custo estimado se tarifa conhecida. Reportar falhas separadamente e análise de sensibilidade tratando falhas como ausência de achados.

### Achados adicionais fora do gabarito estrito

Depois que uma versão B02 estiver congelada, não acrescente achados ao seu
gabarito para pontuar uma execução. Para cada achado gerado sem equivalente
um-a-um no gabarito, mantenha-o em unmatched_generated_issue_ids; ele continua
FP nas métricas estritas, mesmo quando pessoas considerem o achado válido.

Uma avaliação suplementar pode classificar cada item não pareado como
semantically_valid_additional, unsupported_or_invalid ou duplicate. Duas
revisoras avaliam independentemente e uma terceira adjudica. Registre para
cada decisão o ID gerado, evidência literal, justificativa, referências
pseudônimas e adjudicadora. Só aceite como adicional semanticamente válido
após adjudicação; duplicatas semânticas de referência devem ser tratadas como
match um-a-um na anotação estrita quando possível, sem contar TP duplicado.

Publique contagens e proporções suplementares em campos/relatórios separados,
com denominadores e N/A quando não houver revisão completa. Não subtraia
achados válidos dos FP, não altere TP/FP/FN, precisão, recall ou F1 estritos,
e não use a análise suplementar para substituir o gabarito congelado. Se a
análise justificar mudança futura do gabarito, crie nova versão B02, reanote
humanamente e use-a somente em novo experimento; preserve o resultado
estritamente comparável à versão anterior.

## 5. Entregáveis e limites
Manifesto com versão/hash do dataset, modelo, prompts, schema, parâmetros, data, resultados brutos sintéticos e erros; tabela E1/E2 com denominadores e exemplos de acertos/erros. Amostra pequena, uma repetição, anotadoras do próprio grupo e domínio limitado impedem generalização/alegação causal forte; sem testes de significância. Metas antigas de precisão/recall são objetivos futuros, não gates nem resultados. Não coletar dados pessoais ou participantes externos nesta semana sem autorização institucional.
