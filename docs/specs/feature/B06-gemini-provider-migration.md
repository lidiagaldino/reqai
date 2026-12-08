# B06 — Migração do provedor de IA para Gemini

**Status:** adaptador implementado; validação parcial por restrições do ambiente  
**Prioridade:** P0 — integração do motor de análise  
**Rastreabilidade:** RF-05–10, RF-16; RN-09, RN-12–13; RNF-02, RNF-06, RNF-09, RNF-14; T05–T10, T16, S02, S04–S06.

## Objetivo

Substituir a seleção planejada para OpenAI pelo Gemini Developer API, mantendo a fronteira do provedor independente do SDK, o modo fake como padrão, saídas estruturadas com Pydantic e falhas/telemetria sem exposição de conteúdo ou segredos.

## Inspeção e divergência registrada

O repositório está no bootstrap B01: há `AnalysisProvider.generate(snapshot)`, `DeterministicFakeProvider` e uma factory que rejeita `LLM_MODE=openai`. Não há SDK OpenAI ou Gemini, prompt de análise implementado, contrato Pydantic de resposta, caso de uso nem endpoint de análise. A especificação de arquitetura do motor já prevê a fronteira genérica `generate(messages, schema, config) -> ProviderResponse`.

A decisão explícita mais recente do usuário substitui a escolha OpenAI em PRD, arquitetura e backlog. Esta entrega implementa a fronteira genérica e o adaptador Gemini conforme a arquitetura documentada. Mantém intactos a porta de análise e o fake existentes; não inventa nem altera prompts, contrato de análise, regras de negócio, endpoints ou UI inexistentes neste checkout. A integração ponta a ponta continua dependente da futura implementação do caso de uso B06.

## Escopo

- Criar a porta assíncrona `LLMProvider`, os tipos neutros de mensagem/configuração/resposta e erros sanitizados no nível de aplicação.
- Implementar `GeminiProvider` em infraestrutura com o SDK oficial `google-genai`, chamadas assíncronas, Structured Outputs por JSON Schema derivado do modelo Pydantic recebido, validação Pydantic local e contagem de tokens quando retornada.
- Classificar rate limit, timeout, indisponibilidade e saída inválida; não repetir automaticamente, não reparar saída e não fazer fallback para fake.
- Adicionar `LLM_MODE=fake|gemini`, `GEMINI_API_KEY`, `GEMINI_MODEL`, timeout e limite de saída. Fake permanece padrão e não acessa rede.
- Manter o cliente Gemini no composition root da API, fechar recursos no shutdown e manter chave exclusivamente server-side.
- Atualizar documentação normativa, instruções de agentes e skills ReqAI afetadas; remover referências de configuração/dependência OpenAI.
- Cobrir factory e adaptador com testes mockados, sem chamadas reais.

## Fora de escopo

- Criar endpoint/caso de uso de análise, prompts, schemas Pydantic de análise ou regras semânticas que não existem neste checkout.
- Alterar contrato de API/frontend, telas, banco, migrações ou persistência de token usage.
- Executar chamadas Gemini reais, coleta de dados, piloto acadêmico, inferência paga ou mudança de plano.
- Adicionar retry, fallback, ferramentas, RAG, fila ou provedor alternativo.

## Decisões técnicas

1. Usar `gemini-3.5-flash-lite` como padrão configurável. A documentação oficial o lista como versão estável, com suporte a Structured Outputs; a tabela vigente mostra tokens de entrada e saída sem custo no tier gratuito. A disponibilidade e os limites são definidos por projeto e podem mudar; a chave e o projeto precisam ter acesso ao tier.
2. Usar `google-genai` oficial no servidor e a API `client.aio.interactions.create`, hoje recomendada pelo SDK. Preservar papéis separados: mensagens `system` vão em `system_instruction`; mensagens `user` são serializadas como conteúdo de entrada. Nenhuma ferramenta é habilitada.
3. Receber o tipo Pydantic da resposta como argumento do contrato genérico; enviar seu schema em `response_format` e validar novamente com `model_validate_json` antes de retornar. A camada de análise existente decide validação semântica depois.
4. Aplicar timeout total com deadline assíncrono. Erros `429`/quota, timeout, indisponibilidade e resposta inválida têm tipos/códigos estáveis e mensagens públicas genéricas. Não propagar mensagem bruta, corpo HTTP, prompt ou chave do SDK.
5. Token usage do Gemini é opcional: mapear input/output/total disponíveis para campos opcionais; ausência fica `null`, nunca zero inventado. Registrar modelo retornado quando disponível e preservar o solicitado.
6. `LLM_MODE=fake` é o padrão; modo `gemini` exige chave não vazia e modelo. O SDK é lazy/injetável nos testes. O fake B01 e seu contrato ficam intactos.
7. A tabela gratuita do Gemini informa que o conteúdo pode ser usado para melhoria de produtos. Não habilitar dados pessoais/confidenciais; usar somente dados sintéticos/autorizados e revisar os termos atuais antes do uso.

## Estrutura de diretórios prevista

```text
apps/api/src/reqai/
├── application/ports/llm_provider.py       # porta, DTOs e erros neutros
├── infrastructure/llm/gemini_provider.py  # SDK e tradução de erros
├── infrastructure/llm/factory.py          # seleção fake/Gemini
└── infrastructure/settings.py             # configuração GEMINI_*
apps/api/tests/unit/
├── test_gemini_provider.py
└── test_provider_factory.py
docs/specs/feature/B06-gemini-provider-migration.md
```

## Dependências e configuração

- Runtime: `google-genai` oficial, faixa principal `<3.0` conforme orientação de compatibilidade publicada pelo SDK; não adicionar biblioteca OpenAI.
- Testes: pytest já declarado no projeto e `asyncio` da biblioteca padrão; cliente Gemini falso/injetado, sem segredo para CI.
- `LLM_MODE=fake|gemini`, `GEMINI_API_KEY` (segredo), `GEMINI_MODEL=gemini-3.5-flash-lite`, `MAX_OUTPUT_TOKENS` e `ANALYSIS_TIMEOUT_SECONDS`.

## Segurança e dados

O SDK e a chave ficam no backend. O provedor recebe somente mensagens preparadas pelo caso de uso; este adaptador não adiciona IDs de usuário, e-mail, membership ou segredo. Não registrar textos, mensagem de erro bruta, headers nem corpo de resposta. CI e testes usam fake/mocks. Modo Gemini sem chave deve falhar explicitamente, sem trocar para fake; modo fake nunca instancia cliente nem tenta rede.

## Critérios de aceite

- [ ] `LLM_MODE=fake` continua padrão, determinístico, identificado e sem rede; seus testes B01 permanecem verdes.
- [ ] `LLM_MODE=gemini` constrói o adaptador apenas com `GEMINI_API_KEY` não vazia e modelo configurado; erros de configuração não mostram segredo.
- [ ] Adaptador usa `google-genai` assíncrono, repassa instruções/mensagens e schema Pydantic como Structured Output, sem ferramentas/retry/fallback.
- [ ] Resposta JSON válida retorna objeto Pydantic, modelo e contagens de tokens disponíveis; contagens ausentes permanecem nulas.
- [ ] Rate limit, timeout, 5xx/rede e saída ausente/inválida são traduzidos para erros neutros testáveis, sem mensagem bruta do fornecedor.
- [ ] Dependências, exemplos de ambiente, documentação, AGENTS e cópias de skills não descrevem configuração OpenAI ativa; nenhum segredo é exposto ao frontend.
- [ ] Nenhum endpoint, contrato web ou migração de banco muda; nenhum teste faz chamada de rede.
- [ ] Lint e testes unitários aplicáveis passam; qualquer limitação ambiental é informada.

## Plano de implementação

1. Registrar esta spec e atualizar as decisões/documentos OpenAI para Gemini, anotando a substituição explícita.
2. Implementar porta neutra, erros/DTOs e adaptador assíncrono Gemini com schema/uso de tokens.
3. Atualizar settings/factory, preservar fake e configurar lifecycle do cliente sem afetar rotas existentes.
4. Criar testes unitários com cliente mockado para schema, validação, erro, timeout, token usage e seleção de modo.
5. Remover configuração OpenAI obsoleta e atualizar README, documentação normativa, AGENTS e skills espelhadas.
6. Rodar lint, testes unitários e verificações disponíveis; revisar diff e busca por configuração OpenAI residual.

## Pendências

- O caso de uso e o contrato Pydantic de análise ainda não existem neste checkout; a ligação ponta a ponta do provider pertence à implementação desse fluxo.
- A conta/projeto Gemini, a elegibilidade do tier gratuito, limites efetivos e eventual uso institucional de dados precisam ser verificados antes de habilitar o modo real.
- Nenhuma chamada à API real será feita nesta tarefa.
- As skills em `.agents/` estão marcadas como somente leitura pelo ambiente. A tentativa de atualizá-las foi rejeitada; não há cópias `.claude/skills/` neste checkout para sincronização. A atualização das skills afetadas permanece pendente.
- `uv lock` não conseguiu acessar `pypi.org` por falha de DNS e pytest/Ruff não estão instalados no Python 3.13 disponível; testes unitários completos e lockfile não puderam ser produzidos neste ambiente.

## Referências oficiais consultadas

- [Modelo Gemini 3.5 Flash-Lite](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite)
- [Preços e tier gratuito](https://ai.google.dev/gemini-api/docs/pricing)
- [Structured Outputs](https://ai.google.dev/gemini-api/docs/structured-output)
- [Rate limits](https://ai.google.dev/gemini-api/docs/rate-limits)
- [SDK oficial google-genai](https://github.com/googleapis/python-genai)
