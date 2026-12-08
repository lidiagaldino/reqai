# B07-FIX — Diagnóstico sanitizado de rejeições Gemini
- Status: implementada; validação local concluída
- RF/T/S relacionados: RF-05, RF-16, RNF-03, B07, T05, S02, S04
- Objetivo e contexto: uma análise recente foi criada com HTTP 201, mas terminou `FALHA` e a UI mostrou `LLM_REQUEST_REJECTED`. O adaptador atualmente converte qualquer HTTP 4xx em um único código e descarta a causa categórica, e o frontend sugere revisar o conteúdo mesmo quando a falha pode ser chave, permissão, modelo ou schema.
- Dentro do escopo: classificar status HTTP/status canônico do Gemini em códigos sanitizados de autenticação, autorização, modelo, argumento inválido e rejeição genérica; apresentar instrução apropriada na UI; cobrir adaptador e componente sem chamadas externas.
- Fora do escopo: registrar mensagem/corpo bruto do SDK, alterar prompt/schema, trocar modelo, criar retries ou executar inferência real.
- Dependências e decisões pendentes: usar somente código/status padronizado exposto pelo SDK; manter erro desconhecido sanitizado e sem tentativa automática.

## Aceite
- Dado HTTP 400/`INVALID_ARGUMENT`, quando o Gemini rejeitar a solicitação, então a análise persiste como falha com código que orienta a revisar parâmetros/schema e sem culpar a história.
- Dado HTTP 401/`UNAUTHENTICATED`, 403/`PERMISSION_DENIED` ou 404/`NOT_FOUND`, quando ocorrer rejeição, então a resposta identifica respectivamente autenticação, autorização do projeto/modelo ou modelo indisponível.
- Dado erro 4xx desconhecido, quando for persistido, então mensagem/código genéricos permanecem sanitizados; nenhuma mensagem bruta, história, chave ou resposta do SDK aparece nos logs/UI.
- Todos os novos mapeamentos e mensagens são testados com exceções sintéticas; testes não chamam o Gemini.

## Contrato e dados
Sem alteração de forma da API. O campo existente `error.code` aceita códigos adicionais `LLM_INVALID_REQUEST`, `LLM_AUTHENTICATION_FAILED`, `LLM_ACCESS_DENIED` e `LLM_MODEL_UNAVAILABLE`; `LLM_REQUEST_REJECTED` continua para 4xx não classificados. `error.message` permanece sanitizada.

## Segurança e privacidade
Não expor mensagem/corpo bruto nem credenciais da exceção SDK. Só códigos estáveis do provider são usados para classificação; conteúdo da história nunca entra nos logs de erro.

## Plano
1. Testar mapeamentos 400/401/403/404 e rejeição desconhecida com exceções fake.
2. Mapear categorias em mensagens concisas em português no estado FALHA da análise.
3. Atualizar API contract e plano de testes; executar Ruff, Pytest, testes frontend, lint e typecheck aplicáveis.

## Evidências
- `GeminiProvider` agora mapeia status HTTP/canônico 400, 401, 403 e 404 a códigos públicos específicos; rejeições 4xx desconhecidas continuam genéricas. Nenhum texto bruto de exceção é propagado.
- API persiste as categorias existentes no envelope `error`; frontend apresenta orientação específica e não atribui falha genérica ao conteúdo da história.
- Testes unitários do adaptador e de integração da API usam exceções sintéticas; teste de componente cobre as quatro mensagens específicas.
- Atualizados [API_CONTRACT.md](../API_CONTRACT.md) e [TEST_PLAN.md](../TEST_PLAN.md).
- Nenhuma chamada Gemini real foi executada. Análises FALHA já persistidas antes desta mudança conservam o código antigo; a classificação nova só aparece em uma execução posterior.

## Resultado de validação
- API: `pytest -q tests/unit/test_gemini_provider.py tests/integration/test_analysis_api.py` — 25 passaram; Ruff passou. Um aviso externo de depreciação do Starlette `TestClient` com httpx não afeta os testes.
- Frontend: `npm run test -- --run features/analysis/analysis-panel.test.tsx` — 10 passaram; `npm run lint`, `npm run typecheck` e `npm run build` passaram.
- Nenhum teste contatou o Gemini.
