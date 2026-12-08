# B07-FIX — Aderência do prompt ao contrato Pydantic

- Status: implementada; validação local concluída
- RF/T/S relacionados: RF-05, RF-16, RNF-03, B07, T05, S02, S04
- Contexto: uma resposta Gemini chegou ao backend, mas `AnalysisResult.model_validate_json()` a rejeitou como `LLM_OUTPUT_SCHEMA_INVALID`. O schema enviado foi simplificado para evitar 400; o prompt v1 não enumerava regras locais que não são expressas pelo JSON Schema, como formato dos IDs, dimensões únicas e referências cruzadas.

## Escopo
- Usar schema Gemini sem bounds de arrays/texto, padrões regex e defaults; o prompt instrui as cardinalidades, e o Pydantic preserva a validação completa.
- Criar prompt v2 com as invariantes semânticas do modelo Pydantic: cinco dimensões únicas; formatos de IDs `I<n>`, `C<n>`, `R<n>`, `Q<n>`; referências de issue existentes; critérios explícitos com evidência literal; lacunas sem evidência com `missing_information`.
- Preservar o modelo de domínio, schema_version e regras de validação final; registrar o prompt v2 e hash automaticamente.
- Cobrir projeção e prompt com testes offline.

## Fora do escopo
- Alterar respostas Pydantic, taxonomia ou regras de negócio.
- Aumentar `MAX_OUTPUT_TOKENS`, adicionar retry ou executar chamadas reais.

## Critérios de aceite
- A projeção preserva a estrutura mas não envia bounds de arrays; cardinalidades continuam validadas localmente.
- Prompt em uso é versionado como v2 e descreve invariantes não representadas em JSON Schema.
- Pydantic continua sendo a validação final e rejects seguem sanitizados.
- Testes offline verificam projeção, versão/hash do prompt e nenhuma chamada real.

## Plano
1. Ajustar a projeção recursiva para remover todos os bounds de arrays.
2. Criar arquivo `analysis_v2.md`, mudar versão e validar os invariantes do prompt com teste.
3. Atualizar AI Engine spec, plano de testes e backlog.
4. Executar Ruff e Pytest da API/provider.

## Pendência
- A confirmação em Gemini exige nova análise iniciada pela usuária após rebuild. O agente não enviará a chamada.

## Evidências
- Schema Gemini conserva objetos/required/enums/refs sem bounds de arrays; o prompt v2 orienta as cardinalidades e Pydantic valida o contrato completo.
- Prompt v2 explicita IDs, cinco dimensões únicas, referências, evidência literal e limites, com hash calculado e versão persistida.
- Atualizados [AI_ENGINE_SPEC.md](../AI_ENGINE_SPEC.md) e exemplo em [API_CONTRACT.md](../API_CONTRACT.md).
- API/provider: `ruff check` passou e `pytest -q tests/unit/test_gemini_provider.py tests/unit/test_analysis_schema.py tests/integration/test_analysis_api.py` — 37 passaram. Um aviso de depreciação do Starlette TestClient/httpx permanece externo à mudança.
- Nenhuma chamada real será feita; confirmação final do prompt v2 requer uma execução iniciada pela usuária.
