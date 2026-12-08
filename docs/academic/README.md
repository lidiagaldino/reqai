# Documentação acadêmica ReqAI — B12

Relatório acadêmico e material de apresentação preparados a partir das evidências registradas em B01–B12. Estado: **relatório preliminar concluído para o escopo B12**; normalização institucional e gates B11 explicitamente pendentes. A avaliação semântica B10 foi aprovada em 2026-12-07 por decisão consolidada vinculada ao hash v2.

## Arquivos

- [Relatório acadêmico](monografia.md): problema, objetivos, fundamentação, métodos, arquitetura, experimento, resultados, limitações e referências.
- [Roteiro de apresentação e demonstração](apresentacao.md): sequência sugerida, demo sintética do CNPJ Alfanumérico e perguntas previstas.
- [Tabela operacional reproduzível](tables/b10-operational-summary.md): resumo e as 12 tentativas B10 sem conteúdo textual das respostas.
- [Dados operacionais CSV](data/b10-operational-summary.csv), [resumo operacional JSON](data/b10-operational-summary.json) e [dados semânticos CSV](data/b10-semantic-summary.csv).
- [Gráfico de estado](figures/b10-status-by-strategy.svg) e [gráfico de latência agregada](figures/b10-latency-by-strategy.svg).
- [Relatório final B10 com métricas, comparações e gráficos](../../research/results/b10-pilot-b021-20261206.md) e [fechamento metodológico B12](../specs/B12-b10-semantic-closeout.md).
- [Linhagem dos exports operacionais regenerados após a aprovação](../../research/results/b10-pilot-b021-20261206-export-lineage.json), incluindo os hashes anteriores e finais e a confirmação dos hashes originais do manifesto e log.
- [Gerador dos artefatos](scripts/build_b10_artifacts.py).
- [Auditoria offline das propostas assistidas](../../research/evaluation/reviews/b10-pilot-b021-20261206/proposal-audit.md) e [formulários para revisão humana individual](../../research/evaluation/reviews/b10-pilot-b021-20261206/human-approval/README.md).
- [Adendo metodológico B12 v0.1 aprovado](../specs/B12-assisted-semantic-review-v0.1.md), [aprovação consolidada v2](../../research/evaluation/reviews/b10-pilot-b021-20261206/consolidated-approval-v2.md) e [mapeamento revelado após aprovação](../../research/results/b10-pilot-b021-20261206-revealed-blind-map.json).
- [Auditoria acadêmica crítica](ACADEMIC_REVIEW.md): achados, correções aplicadas e pendências.

## Reprodução

Na raiz do repositório:

```sh
python3 docs/academic/scripts/build_b10_artifacts.py
python3 docs/academic/scripts/build_b10_artifacts.py --check
```

O gerador usa somente a biblioteca padrão do Python. Usa o export JSON do experimento `b10-pilot-b021-20261206` como fonte de resultados operacionais e semânticos, reconcilia as tentativas com o CSV e o log append-only e verifica os hashes B02/protocolo do manifesto. Grava apenas em `docs/academic/{data,tables,figures}/`. Não faz chamadas de rede nem lê o mapa interno; os resultados aprovados já estão nos exports versionados. As saídas são determinísticas para os mesmos exports.

## Estado das evidências

- **Resultados operacionais observados:** 12 tentativas reais; 11 concluídas e uma falha incompleta. A aprovação semântica encerrou o cegamento; o relatório final apresenta associação estratégia/história e mantém a chave revelada em arquivo separado.
- **Resultado estrutural:** 24/24 critérios das 11 respostas concluídas têm os campos Dado/Quando/Então não vazios. Isso não mede qualidade semântica nem confirma conformidade com parser Gherkin.
- **Métricas semânticas:** calculadas para 11 respostas e cinco pares após aprovação humana consolidada do conjunto v2; a proveniência `ai_assisted_proposal` permanece. O método foi aprovado após a coleta e não constitui avaliação independente ou adjudicação.
- **B11:** gates automatizados passaram segundo a spec; navegação de navegador, Supabase real e inspeção visual manual permanecem pendentes. Não foi medido percentual de cobertura.

O documento separa dados operacionais, verificações estruturais e avaliações humanas. Nenhum conteúdo do corpus congelado B02 foi alterado para criar estes materiais.
