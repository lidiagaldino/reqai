# B07-FIX — Reserva de quota PostgreSQL
- Status: validação parcial
- RF/T/S relacionados: RF-05, RNF-07, RNF-14, B07, T05, S05
- Objetivo e contexto: corrigir falsos HTTP 429 ao iniciar uma análise Gemini quando `usage_daily` não contém reservas no dia. A execução da API confirmou que usa `postgres/reqai`, `LLM_MODE=gemini`, limite 12 e contadores globais/workspace zerados. A reserva atual interpreta `CursorResult.rowcount` de um UPSERT como prova de que a linha foi afetada; o resultado DML não é uma verificação portátil o bastante para esse contrato.
- Dentro do escopo: trocar a verificação de `rowcount` por `INSERT ... ON CONFLICT ... RETURNING`; cobrir reserva inicial, incremento, limite e rollback atômico da quota global/workspace; documentar a validação PostgreSQL pendente se o banco de teste não estiver disponível.
- Fora do escopo: mudar modelo Gemini, limite configurado, UX, contrato HTTP, migration, política de retries ou chamar a API externa.
- Dependências e decisões pendentes: manter a quota diária atual, sem inferência real; testar PostgreSQL se `TEST_DATABASE_URL` estiver configurado.

## Aceite
- Dado `usage_daily` vazio e um provider real configurado, quando a primeira reserva for feita, então a linha global e a linha do workspace serão gravadas e a análise seguirá sem HTTP 429.
- Dado contador abaixo do limite, quando uma nova reserva for feita, então o contador será incrementado atomicamente.
- Dado contador no limite, quando reservar novamente, então a operação retornará `AnalysisQuotaExceeded` e nenhum provider será chamado.
- Dado limite de workspace atingido após reservar global, quando a operação falhar, então a transação reverterá ambas as alterações.
- Os testes não fazem chamada real ao Gemini; respostas fake determinísticas permanecem sem consumo de quota externa.

## Contrato e dados
Sem alteração de endpoint ou schema. O UPSERT reserva uma chamada apenas quando `RETURNING` devolve a linha inserida/atualizada; ausência de linha representa conflito cujo contador já atingiu o limite. A decisão não depende do `rowcount` do driver.

## Segurança e privacidade
Quota global e por workspace continuam atômicas; não limpar nem redefinir contadores para contornar erro. Nenhuma chave, payload da história ou credencial entra em logs ou testes.

## Plano
1. Adicionar testes de reserva bem-sucedida, incremento, limite e rollback sem rede externa.
2. Implementar a leitura da linha retornada pelo UPSERT.
3. Executar testes unitários/integração disponíveis, Ruff e revisão; registrar se PostgreSQL real permaneceu indisponível.

## Evidências
Implementação: `SqlAlchemyAnalysisRepository._reserve` agora usa `RETURNING scope_id`, sem consultar `CursorResult.rowcount`. Há cobertura SQLite para inserção inicial, incremento, limite sem alteração de contador e rollback da reserva global se o escopo workspace rejeitar. O teste PostgreSQL equivalente é opt-in e requer `TEST_DATABASE_URL` para banco descartável.

Validação executada em `apps/api`: `.venv/bin/ruff check src tests/unit tests/integration/test_analysis_api.py tests/integration/test_analysis_quota_postgres.py migrations` passou; `.venv/bin/pytest -q tests/unit tests/integration/test_analysis_api.py` — 48 passaram, com um aviso de depreciação Starlette/httpx. A verificação real em PostgreSQL não foi executada porque o ambiente de desenvolvimento não disponibiliza acesso ao socket Docker nem `TEST_DATABASE_URL`. A usuária ainda precisa reconstruir o serviço `api` para carregar o código atualizado. Nenhuma chamada Gemini real foi feita.
