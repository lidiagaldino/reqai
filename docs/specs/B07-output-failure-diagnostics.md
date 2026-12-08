# B07-FIX — Diagnóstico de respostas Gemini incompletas ou inválidas

- Status: implementada; validação local concluída
- RF/T/S relacionados: RF-05, RF-16, RNF-03, B07, T05, S02, S04
- Contexto: uma execução após reduzir o schema terminou como `LLM_INVALID_RESPONSE`, exibido na UI como “O provedor retornou um resultado inválido”. Esse código reúne saída interrompida, JSON/modelo Pydantic inválido, ausência de conteúdo e falha de evidência literal; a análise salva não preserva dados suficientes para distinguir essas causas retroativamente.

## Escopo
- Mapear `interaction.status == incomplete` para código sanitizado próprio, orientando conferir `MAX_OUTPUT_TOKENS`.
- Mapear falha de parse/validação Pydantic para erro de schema de saída.
- Mapear rejeição determinística de evidência literal para erro semântico separado.
- Exibir mensagens próprias na UI e persistir somente código/mensagem sanitizados.
- Testar com respostas e falhas sintéticas, sem rede.

## Fora do escopo
- Persistir ou logar texto bruto/trecho da resposta do Gemini ou erros do Pydantic.
- Aumentar automaticamente `MAX_OUTPUT_TOKENS`, fazer retry ou iniciar inferência real.
- Reclassificar análises FALHA já persistidas.

## Critérios de aceite
- Status `incomplete` retorna `LLM_OUTPUT_INCOMPLETE` e não é apresentado como schema recusado.
- JSON incompatível com o modelo retorna `LLM_OUTPUT_SCHEMA_INVALID`.
- Citação que não pertence ao snapshot retorna `LLM_OUTPUT_EVIDENCE_INVALID`.
- Mensagens front-end orientam a próxima verificação sem exibir conteúdo privado.
- Testes unitários/API/UI cobrem os caminhos com fixtures sintéticas.

## Decisões técnicas e segurança
- Não armazenar resposta do provider nem `ValidationError.errors()`; a superfície pública contém somente categorias estáveis.
- `LLM_INVALID_RESPONSE` permanece como fallback para resposta ausente/inclassificável.
- O limite de saída permanece configurável; nenhuma inferência será iniciada para validar a mudança.

## Plano
1. Criar categorias de erro na porta de aplicação e mapear status/validação no adaptador e caso de uso.
2. Mapear códigos na UI e no contrato REST.
3. Adicionar testes sintéticos ao provider, API e componente.
4. Executar Ruff, Pytest e testes/lint/typecheck frontend aplicáveis.

## Pendência
- Para classificar uma falha já salva ou confirmar uma execução corrigida, será necessária uma nova análise iniciada pela usuária. Isso fará uma chamada real ao Gemini; o agente não fará essa chamada.

## Evidências
- `incomplete` tem um código separado; erro Pydantic e evidência literal também são classificados separadamente. O texto bruto nunca compõe o erro persistido.
- Teste de integração confirma que citação inventada é descartada e salva somente `LLM_OUTPUT_EVIDENCE_INVALID`.
- API: Ruff passou; 35 testes unitários/integração focados passaram. Frontend: 13 testes do painel, ESLint, TypeScript e build Next.js passaram.
- Atualizados [API_CONTRACT.md](../API_CONTRACT.md) e [TEST_PLAN.md](../TEST_PLAN.md).
- Nenhuma inferência real foi feita. Falhas antigas continuam com `LLM_INVALID_RESPONSE` até nova tentativa explícita.
