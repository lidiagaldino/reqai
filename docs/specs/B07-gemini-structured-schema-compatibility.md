# B07-FIX — Compatibilidade do schema Structured Outputs Gemini

- Status: implementada; validação local concluída
- RF/T/S relacionados: RF-05, RF-16, RNF-03, B07, T05, S02, S04
- Objetivo: corrigir `400 INVALID_ARGUMENT` no envio de análises Gemini, mantendo os contratos de saída validados pelo domínio.
- Inspeção: `AnalysisResult.model_json_schema()` gera 5,8 KB, 12 `$defs`, 15 `maxItems` (incluindo limites 50/10), três `minItems` e quatro `pattern`. A documentação atual do Gemini alerta que schemas complexos podem ser recusados; limites de arrays aumentam a quantidade de estados da gramática.

## Escopo
- Criar uma projeção de schema específica do provider que remova restrições textuais/regex e defaults (`minLength`, `maxLength`, `pattern`, `default`), além de `maxItems` acima de 10; preservar cardinalidades pequenas e a lista fixa de cinco dimensões.
- Preservar tipos, propriedades, obrigatoriedade, enums, referências e estrutura da resposta.
- Continuar validando toda a resposta com `AnalysisResult.model_validate_json()` e as regras de negócio existentes; limites e padrões Pydantic permanecem obrigatórios no backend.
- Cobrir a projeção do payload e a validação local com testes sem rede.

## Fora do escopo
- Alterar saída Pydantic, prompts, modelo, endpoint, tentativas/retries, quotas ou comportamento do fake.
- Fazer chamadas reais ao Gemini.

## Critérios de aceite
- O payload Gemini não inclui limites de texto, regex, defaults ou `maxItems` maiores que 10; preserva `quality` com cardinalidade exata cinco e arrays pequenos limitados.
- Propriedades, tipos, `required`, enums, `$defs`/`$ref`, validação semântica e hashes do contrato permanecem preservados.
- Uma resposta acima de um limite Pydantic continua falhando na validação local, mesmo que a gramática remota não aplique o limite.
- Testes unitários cobrem redução do schema e validação local; Ruff e suíte focada passam sem inferência.

## Decisões e segurança
- A projeção acontece somente na infraestrutura Gemini. O modelo Pydantic de domínio continua sendo a fonte da verdade e a resposta é validada novamente em Python.
- Não logar schema completo, entrada da história, credenciais nem corpo bruto da rejeição.

## Plano
1. Implementar cópia recursiva do JSON Schema com remoção dos metadados/limites listados.
2. Usar a projeção no `response_format.schema` e testar que a estrutura semântica restante é preservada.
3. Adicionar teste sintético mostrando que Pydantic ainda rejeita saída além do limite original.
4. Atualizar a especificação do motor, plano de testes e backlog; executar testes locais.

## Pendência
- Uma nova análise real, executada pela usuária após reconstruir o serviço, é necessária para confirmar se a rejeição era causada pela complexidade do schema. O agente não fará essa chamada.

## Evidências
- A projeção recursiva remove `minLength`, `maxLength`, `pattern`, `default` e `maxItems` maiores que 10; mantém `minItems` e `maxItems` de até 10, incluindo `quality` exatamente cinco. O modelo Pydantic do domínio e seu hash não mudam.
- Testes confirmam que tipos/required/$ref sobrevivem à projeção e que uma resposta acima do limite original ainda termina como `LLM_INVALID_RESPONSE` na validação local.
- `apps/api/.venv/bin/ruff check src/reqai/infrastructure/llm/gemini_provider.py tests/unit/test_gemini_provider.py` passou; `pytest -q tests/unit/test_gemini_provider.py tests/integration/test_analysis_api.py` — 27 passaram. Nenhuma chamada real foi executada.
- Atualizados [AI_ENGINE_SPEC.md](../AI_ENGINE_SPEC.md) e [TEST_PLAN.md](../TEST_PLAN.md).
