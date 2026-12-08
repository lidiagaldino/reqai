# B12 — Relatório acadêmico e apresentação

- Status: relatório acadêmico B10/B12 concluído para o escopo aprovado em 2026-12-07; métricas semânticas, comparação dos pares, exports e gráficos finais gerados offline. Formatação institucional e gates B11 continuam como limitações.
- RF/T/S relacionados: RF-19, RF-20; T19, T20; backlog B02, B08, B10, B11 e B12.
- Objetivo e contexto: organizar documentação acadêmica com evidências reais B01–B11, reproduzir tabelas e gráficos exclusivamente a partir do piloto B10 existente e preparar roteiro de apresentação/demonstração.
- Dentro do escopo: introdução e objetivos; fundamentação com fontes bibliográficas verificáveis; metodologia; arquitetura; dataset/rubrica/gabaritos; desenho experimental; resultados operacionais e semânticos B10; resultados técnicos/testes B11; tabelas/gráficos por estratégia, categoria, história e pares; discussão, validade, limitações, trabalhos futuros; roteiro de apresentação e demo CNPJ Alfanumérico; gerador determinístico de relatórios.
- Fora do escopo: nova chamada Gemini, alteração do corpus B02 congelado, inventar avaliações independentes/adjudicações, declarar cobertura percentual não medida ou modificar os resultados originais B10.
- Decisão registrada: em 2026-12-07, Lidia Galdino aprovou as 307 decisões pelo SHA-256 v2; a revisão individual assistida ocorreu após a coleta. O relatório permanece Markdown preliminar até existir modelo institucional de monografia/formatação.

## Aceite

- Dado o manifesto e o log append-only `b10-pilot-b021-20261206`, quando o gerador for executado, então as tabelas CSV/Markdown e figuras SVG serão derivadas dos registros finais do piloto e incluirão checagens de integridade/proveniência.
- Dado qualquer resultado acadêmico, quando reportado, então será identificado como operacional, estrutural ou semântico e terá denominadores/proveniência; métricas semânticas refletem a aprovação humana consolidada e o método pós-coleta assistido por IA.
- Dado o material B01–B11, quando sintetizado, então contagens e status serão rastreáveis a arquivos/execuções documentados, sem inventar aprovação humana, referências ou cobertura.
- Dado o corpus B02, quando a documentação/gerador for criada, então arquivos congelados e suas hashes permanecerão sem alteração.
- Dado o roteiro de demonstração, quando seguido em ambiente local, então usa `LLM_MODE=fake`, dados sintéticos e não requer inferência Gemini.

## Contrato e dados

- Fontes operacionais: `research/experiments/runs/b10-pilot-b021-20261206/{manifest.json,executions.jsonl}` e exports existentes `research/results/`.
- Fontes semânticas: anotações e pares convertidos em `research/evaluation/annotations/approved/b10-pilot-b021-20261206/`, vinculados ao registro v2 aprovado e com proveniência `ai_assisted_proposal`.
- Propostas recebidas: `research/evaluation/packages/reqai-avaliacao-assistida.zip`; auditoria e registro de aprovação em `research/evaluation/reviews/b10-pilot-b021-20261206/`.
- O mapa interno só foi aberto após a aprovação explícita; cruzamento divulgado em `research/results/b10-pilot-b021-20261206-revealed-blind-map.json`.
- Fontes técnicas: spec B11, `docs/TEST_PLAN.md`, `docs/ARCHITECTURE.md`, specs B02/B08/B10, suíte e resultados documentados.
- Saídas acadêmicas ficam sob `docs/academic/`; gerador usa Python stdlib e somente leitura nos artefatos de origem.
- Nenhuma alteração de API, banco, corpus ou contrato de produto.

## Segurança e privacidade

- Não executar inferência, acessar segredos ou reproduzir conteúdo integral de histórias/respostas do piloto na monografia.
- Usar apenas IDs pseudônimos de amostra/execução quando necessários; não expor a chave de cegamento nem dados pessoais de avaliadores.
- Gerador deve abrir os artefatos B10 em leitura e gravar apenas saídas sob `docs/academic/`.

## Plano

1. Auditar exports, manifesto, log, packet cego, formulário de anotação, corpus, propostas recebidas e evidências B11; fixar limites dos resultados reportáveis.
2. Criar gerador stdlib com invariantes e saídas tabulares/gráficas reproduzíveis.
3. Escrever relatório e referências verificadas; incorporar métricas apenas após o registro da aprovação humana consolidada por hash.
4. Criar roteiro da apresentação e demo CNPJ sintética; atualizar backlog para status parcial.
5. Executar gerador, conferir saídas e hashes B02, validar Markdown/CSV/SVG e registrar evidências nesta spec.

## Evidências

- Referências da fundamentação foram conferidas em fontes primárias/oficiais: ISO/IEC/IEEE, anais NeurIPS, ICLR/OpenReview, ACM/CHI, Springer, Frontiers, Cucumber e artigo de Dan North.
- `python3 docs/academic/scripts/build_b10_artifacts.py` — gerou JSON/CSV/Markdown e dois SVG; a geração usou o JSON exportado existente, reconciliou as 12 tentativas com CSV e JSONL e conferiu hashes B02/protocolo do manifesto.
- `python3 docs/academic/scripts/build_b10_artifacts.py --check` — passou; saídas geradas correspondem aos exports atuais.
- `research.evaluation.assisted_review validate` confirmou estado aprovado, 11 respostas, cinco pares, 307 decisões e SHA-256 v2 antes da leitura do mapa; conversão gerou 11 anotações assistidas e cinco avaliações de pares.
- Exports finais incluem métricas por estratégia, categoria e história, comparação dos cinco pares, operação das 12 tentativas, falha `LLM_OUTPUT_INCOMPLETE`, diagnóstico da ausência de HTTP 503 e três gráficos SVG.
- Aprovação humana consolidada: `explicit_user_confirmation`, `approve_all`, aprovada em 2026-12-07 por Lidia Galdino, sem exceções; conjunto `2dc50b94f66ed1be0ea14b3e2719f1f1d66b0fdbb1a5f46b2177806a282c35a8`.
- Suíte de pesquisa offline: 55 passaram; Ruff passou; schemas de avaliação aprovados.
- `python3 -c '...ast.parse(...); ET.parse(...)...'` — sintaxe do gerador e os dois SVGs XML válidos.
- Validação local de links Markdown — links relativos em README, relatório, apresentação e tabela válidos.
- Os formulários individuais permanecem pendentes como artefatos de proposta; a aprovação válida das 307 decisões está no registro consolidado e nas anotações convertidas, sem alegar 307 aprovações individuais independentes.
- A reconciliação de hashes do manifesto passou; export JSON, CSV e Markdown foram identificados e as saídas geradas contêm hashes de proveniência. Nenhuma chamada Gemini nem alteração do corpus ocorreu.
- Fontes B02 e registros originais foram tratados somente em leitura; nenhuma chamada de rede/inferência foi executada. As classificações convertidas preservam `ai_assisted_proposal`; não alegar independência ou adjudicação no B10.
- A validação humana consolidada das classificações foi registrada após a coleta. Percentual de cobertura de código e validação visual/browser B11 permanecem pendentes.
- As decisões finais e respectivos limites estão no [fechamento B10/B12](B12-b10-semantic-closeout.md) e na [auditoria](../../research/evaluation/reviews/b10-pilot-b021-20261206/proposal-audit.md). A aprovação consolidada não cria segunda avaliação independente ou adjudicação.
