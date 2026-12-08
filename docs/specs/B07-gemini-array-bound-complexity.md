# B07-FIX — Limites de arrays na gramática Gemini

- Status: implementada; validação local concluída
- RF/T/S relacionados: RF-05, RF-16, RNF-03, B07, T05, S02, S04
- Contexto/evidência: o schema sem `minItems`/`maxItems` foi aceito pela API Gemini e a resposta chegou à validação Pydantic (`LLM_OUTPUT_SCHEMA_INVALID`). Ao reintroduzir limites pequenos, inclusive `quality` 5 e arrays internos 10, a execução voltou a falhar antes da resposta com `LLM_INVALID_REQUEST`. Essa comparação controlada indica que a quantidade agregada de bounds aumenta demais a gramática para o schema atual.

## Escopo
- Remover todo `minItems` e `maxItems` somente da projeção enviada ao Gemini.
- Manter o prompt v2 com cardinalidades e invariantes semânticas explícitas.
- Preservar integralmente validação Pydantic e regras de negócio no servidor.
- Testar a projeção e os limites locais sem inferência.

## Fora do escopo
- Remover limites do modelo de domínio, alterar contrato de resposta, trocar provedor/modelo ou aumentar tokens automaticamente.
- Fazer chamada real Gemini.

## Critérios de aceite
- Schema remoto não possui bounds de arrays e continua preservando objetos, tipos, required, enums, refs e demais estrutura.
- Prompt v2 especifica cardinalidade/categorias necessárias à geração.
- Pydantic rejeita qualquer saída acima/abaixo dos limites do contrato local.
- Testes focados e Ruff passam sem rede.

## Plano
1. Atualizar a projeção para remover `minItems` e `maxItems` em qualquer nível.
2. Atualizar testes e documentação para refletir validação remota permissiva e validação local autoritativa.
3. Executar Ruff e Pytest focado.

## Pendência
- Confirmação de que a projeção final elimina o 400 exige uma análise manual nova após reconstruir a API. Isso consumirá uma chamada Gemini; o agente não fará essa chamada.

## Evidências
- Projeção remove `minItems` e `maxItems` de todos os nós do schema enviado ao Gemini, sem remover bounds do modelo de domínio.
- O prompt v2 já explicita quality=5 e os limites locais; `AnalysisResult` continua validando as cardinalidades, IDs e referências.
- Ruff passou; `pytest -q tests/unit/test_gemini_provider.py tests/unit/test_analysis_schema.py tests/integration/test_analysis_api.py` — 37 passaram. Nenhuma chamada Gemini real foi feita.
- A evidência da regressão aponta para bounds agregados: sem eles a requisição anterior chegou ao Pydantic; com bounds até 10 o 400 voltou. Confirmação final em runtime aguarda teste manual.
