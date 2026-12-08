# B12 — Auditoria acadêmica crítica
- Status: auditoria documental e fechamento semântico B10 concluídos; os resultados assistidos foram aprovados posteriormente pelo hash v2.
- RF/T/S relacionados: B12; `docs/EXPERIMENT_PROTOCOL.md`; validação documental de B10/B11.
- Objetivo e contexto: revisar criticamente os materiais acadêmicos existentes, confrontando afirmações com fontes bibliográficas, protocolo, exports e implementação real, sem reescrever o trabalho nem alterar evidências experimentais.
- Dentro do escopo: identificar incoerências, corrigir afirmações comprovadamente incorretas ou excessivas, registrar pendências em `docs/academic/ACADEMIC_REVIEW.md`, atualizar prosa acadêmica e gerador, e corrigir defeito reproduzível de métrica e seu teste sem tocar nos dados experimentais.
- Fora do escopo da etapa documental anterior à aprovação: editar dataset/gabarito, manifesto, log, executar chamadas Gemini ou abrir/revelar o mapeamento antes de autorização explícita.
- Estado posterior: a usuária aprovou em 2026-12-07 o conjunto v2 de 307 decisões pelo SHA-256 `2dc50b94f66ed1be0ea14b3e2719f1f1d66b0fdbb1a5f46b2177806a282c35a8`; o mapa foi lido somente após essa aprovação, as métricas foram calculadas e o relatório final foi publicado. A mudança metodológica pós-coleta e a falta de independência/adjudicação permanecem explícitas.

## Aceite
- Dado o relatório acadêmico e o código atuais, quando a auditoria terminar, então cada achado material terá evidência, impacto, correção aplicada ou pendência explícita.
- Dado o protocolo e a metodologia pós-coleta, quando a revisão descrever inferência, prompting, desenho e avaliação humana, então distinguirá os conceitos e identificará a mudança temporal e suas ameaças à validade.
- Dado que o mapeamento cego e as classificações estavam protegidos/pendentes durante a auditoria inicial, quando a documentação daquela etapa foi atualizada, então não revelou a associação cega nem publicou métricas/aprovações inexistentes. A revelação e publicação posteriores ficaram condicionadas à confirmação humana explícita.
- Dado que resultados operacionais e técnicos têm fontes existentes, quando forem mencionados, então terão origem rastreável e não serão extrapolados.

## Contrato e dados
Somente `docs/academic/**`, `docs/BACKLOG.md`, este arquivo de especificação, `research/evaluation/metrics.py` e seu teste em `research/tests/test_experiment_metrics.py`. Exports, dados, gabaritos, protocolo hasheado e código do produto são somente leitura.

## Segurança e privacidade
Não abrir `research/evaluation/internal/**` nem reproduzir dados que desfaçam o cegamento. Não expor segredos. Nenhuma chamada de rede para providers ou execução do experimento.

## Plano
1. Inspecionar materiais acadêmicos, referências, protocolo, exports e implementação correspondente.
2. Registrar achados com severidade, fonte e ação; corrigir apenas erros demonstráveis.
3. Corrigir a interpretação computacional de F1 no caso sem predições, com teste unitário.
4. Validar artefatos acadêmicos reproduzíveis e o teste focal; revisar o diff sem modificar evidências experimentais.

## Evidências
- Achados, correções e pendências rastreados em `docs/academic/ACADEMIC_REVIEW.md`.
- F1 corrigido para usar `2TP/(2TP+FP+FN)` e teste focal executado: `UV_OFFLINE=1 UV_CACHE_DIR=/private/tmp/reqai-uv-cache PYTHONPATH=apps/api/src:. uv run --offline --project apps/api python -m pytest research/tests/test_experiment_metrics.py -q` — 13 passaram.
- Suíte completa de pesquisa executada offline após a aprovação e implementação dos exports finais: `PYTHONPATH=apps/api/src:. UV_CACHE_DIR=/private/tmp/reqai-uv-cache uv run --offline --project apps/api pytest research/tests -q` — 56 passaram.
- Ruff em `research/evaluation` e `research/tests` — passou.
- `python3 docs/academic/scripts/build_b10_artifacts.py` — regenerou artefatos acadêmicos apenas a partir dos exports existentes.
- `python3 docs/academic/scripts/build_b10_artifacts.py --check` — artefatos acadêmicos reproduzíveis conferem com os logs e exports existentes.
- `research.evaluation.assisted_review validate` confirmou aprovação, hash v2, 11 respostas, cinco pares e 307 decisões; schemas, exports e SVGs foram validados offline.
- Nenhuma chamada Gemini ou repetição experimental; corpus/gabaritos, protocolo hashado e log append-only originais não foram alterados. Cobertura percentual B11 permanece sem alegação.
- Relatório final e método estão em [B12-b10-semantic-closeout.md](B12-b10-semantic-closeout.md) e [ACADEMIC_REVIEW.md](../academic/ACADEMIC_REVIEW.md).
