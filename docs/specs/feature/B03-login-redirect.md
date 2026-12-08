# B03 — Navegação imediata após login

- Status: implementada; validação com Supabase real pendente
- RF relacionados: RF-01; critérios de aceite de autenticação definidos em `B03-auth-layout.md`.
- Objetivo: levar a pessoa para `/workspaces` assim que o Supabase aceitar as credenciais, sem aguardar a requisição de identidade à API terminar.
- Escopo: desacoplar o retorno de `signIn` da validação de identidade; manter a validação de `GET /v1/me` em andamento; preservar o `AuthGuard` como bloqueio até a API confirmar o JWT; cobrir validação lenta e rejeição do token.
- Fora do escopo: alterar autenticação Supabase, contratos REST, permissões, rotas de workspace ou qualquer verificação JWT do backend.

## Aceite

- Dado que o Supabase aceitou as credenciais e `GET /v1/me` ainda está pendente, quando o formulário de login terminar, então a navegação para `/workspaces` pode ocorrer enquanto a guarda exibe estado de validação.
- Dado `GET /v1/me` ainda não confirmado, então o `AuthGuard` não renderiza conteúdo privado.
- Dado JWT rejeitado pela API, então o token local é encerrado e a guarda não libera conteúdo privado.
- Dada identidade confirmada pela API, então a guarda libera a rota protegida.

## Decisão técnica e segurança

- `signIn` inicia `validateSession` sem aguardá-lo para que o formulário navegue; o provider continua responsável por atualizar o estado da sessão. O fluxo de cadastro permanece como definido em B03.
- A rota protegida continua condicionada a `status === "authenticated"`, que só ocorre após `GET /v1/me` responder com sucesso.
- Não copiar tokens para armazenamento próprio, não confiar na sessão client-side como autorização e não alterar a validação de JWT do backend.

## Testes e plano

1. Testar que `signIn` retorna com o Supabase concluído enquanto a API permanece pendente.
2. Confirmar que identidade válida posteriormente libera a sessão e JWT rejeitado continua encerrando-a.
3. Executar os testes de autenticação do frontend, lint e typecheck.

## Evidências

- Inspeção: `LoginForm` já chama `router.replace("/workspaces")`, mas aguarda `signIn`; `signIn` aguardava a validação de `/v1/me`. `AuthGuard` já impede renderização privada enquanto a validação está pendente.
- Implementação: o login inicia a validação da API em segundo plano. O formulário segue para `/workspaces` após sucesso do Supabase, e `AuthGuard` continua bloqueando a área privada até confirmação do JWT.
- `cd apps/web && npm test -- --reporter=dot features/auth/auth-provider.test.tsx features/auth/login-form.test.tsx features/auth/auth-guard.test.tsx`: 3 arquivos, 13 testes passaram, incluindo validação da API pendente e rejeição do JWT.
- `cd apps/web && npm run lint`: passou.
- `cd apps/web && npm run typecheck`: passou após execução sequencial com o build.
- `cd apps/web && npm run build`: passou.
- Limitação: não foi possível validar o fluxo no container nem consultar logs, pois o socket local do Docker está inacessível neste ambiente. A validação end-to-end com sessão Supabase real continua pendente.
