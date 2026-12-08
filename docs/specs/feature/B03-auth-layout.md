# B03 — Autenticação e layout principal

- Status: implementada; validação de integração pendente
- RF/T/S relacionados: RF-01, RF-22 (somente estrutura visual do seletor), T01, A01 e A02.
- Objetivo e contexto: oferecer entrada e cadastro por Supabase Auth, manter a sessão entre rotas e fornecer o shell responsivo inicial do ReqAI. O backend já verifica JWT Supabase e sincroniza a identidade em `GET /v1/me`; essa fronteira deve continuar sendo a autoridade para aceitar a sessão na aplicação.
- Dentro do escopo: tokens e componentes compartilhados do design system, layout com navegação responsiva e seletor de workspace sem dados, login/cadastro, sessão/logout, proteção de páginas privadas, erros e estados acessíveis, testes automatizados.
- Fora do escopo: criar/listar/trocar workspaces de verdade, membership/papéis, projetos, requisitos, análise, recuperação de senha, OAuth e mudanças no contrato de `GET /v1/me`.
- Dependências e decisões pendentes: configuração Supabase pública existente em `apps/web/.env.local`; URLs públicas são publicáveis, nenhuma chave de serviço é aceita pelo frontend. Endpoints de workspace dependem de B04.

## Aceite
- Dado visitante sem sessão, quando acessar uma rota privada, então nenhum conteúdo privado é exibido e a navegação o leva a `/login`.
- Dada sessão recuperada ou recém-autenticada, quando o frontend confirmar o access token em `GET /v1/me`, então libera o shell privado; JWT ausente/inválido continua recebendo 401 no backend.
- Dado usuário autenticado, quando encerrar a sessão, então Supabase limpa a sessão local e o frontend retorna para `/login`.
- Dado usuário em `/login` ou `/signup`, quando autenticar/cadastrar com sucesso, então recebe feedback e segue para `/workspaces`; cadastro aguardando confirmação de e-mail informa essa etapa sem inventar uma sessão.
- Dado erro do Supabase ou da API, quando ocorrer, então o formulário/layout informa o problema em português e oferece nova tentativa onde aplicável sem revelar token ou resposta bruta.
- Dado viewport móvel, quando navegar, então menu acessível por teclado expõe as mesmas entradas do desktop; o layout mantém foco visível, rótulos e anúncio de carregamento.
- Dado usuário autenticado, quando visualizar o seletor de workspace em B03, então vê um estado vazio/desabilitado sem workspace ou ação fictícia; operações reais são de B04.

## Contrato e dados
- Reutilizar `GET /v1/me` com `Authorization: Bearer <access_token>` como verificação server-side existente; não criar endpoints nem alterar DTO.
- Criar cliente Supabase browser único e provider de autenticação com estado de inicialização, sessão, identidade API e falha recuperável. A persistência/renovação do token fica sob Supabase Auth; não duplicar token em armazenamento próprio.
- Criar `/signup` e manter `/login`, ambas com componentes compartilhados. Rotas privadas ficam sob layout protegido e shell em `/workspaces`.
- Seletor de workspace sem integração de dados até B04.

## Segurança e privacidade
- Frontend nunca decide se um JWT é válido: envia o token ao backend, que valida assinatura, `iss`, `aud` e `exp` antes de sincronizar identidade. A guarda de rota melhora o fluxo da interface; toda futura rota de dados continua obrigada a autorizar no backend.
- Não renderizar conteúdo privado até `GET /v1/me` confirmar identidade. Falha de rede/5xx mantém estado de recuperação; 401 encerra a sessão inválida e redireciona para login.
- Somente `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY` e URL pública da API podem estar no bundle. Não usar service role, não registrar tokens, senhas ou payloads de autenticação.
- Logout deve limpar a sessão via Supabase e limpar o estado de identidade em memória.

## Plano
1. Adicionar testes de UI para login, cadastro, estados de sessão, erro/logout, guarda de rota e shell responsivo; reforçar testes JWT de backend para token inválido/malformado e configuração indisponível se houver lacuna.
2. Implementar provider/contexto de sessão, singleton Supabase e guarda de rotas validada por `/v1/me`.
3. Criar páginas compartilhadas de login/cadastro, shell responsivo e estado vazio do seletor; reutilizar componentes shadcn existentes e tokens visuais.
4. Rodar Vitest, lint, typecheck e build do frontend; rodar testes unitários/API aplicáveis sem chamadas externas. Inspecionar diff e atualizar backlog com evidência real.

## Evidências
- Inspeção inicial: há `LoginForm`, cliente Supabase browser e testes de renderização mínimos; backend já possui verificador JWT e testes unitários/integração para `/v1/me`.
- `cd apps/web && npm test -- --reporter=dot`: 4 arquivos, 14 testes passaram.
- `cd apps/web && npm run lint`: passou.
- `cd apps/web && npm run typecheck`: passou.
- `cd apps/web && npm run build`: passou; rotas `/`, `/login`, `/signup` e `/workspaces` compiladas.
- `cd apps/api && UV_CACHE_DIR=/private/tmp/reqai-uv-cache uv run --offline pytest tests/unit/test_auth.py`: 8 testes passaram.
- `cd apps/api && UV_CACHE_DIR=/private/tmp/reqai-uv-cache uv run --offline ruff check tests/unit/test_auth.py`: passou.
- Tentativa de subir PostgreSQL isolado para `tests/integration/test_identity_api.py` bloqueada porque o socket local do Docker não está acessível; teste de integração não executado.
- Nenhuma sessão Supabase real foi criada. Os testes web usam cliente/Auth e endpoint de identidade mockados; o backend é verificado com tokens assinados de teste.
- Limitações: validação end-to-end com Supabase e integração de identidade com PostgreSQL ficam pendentes por ambiente; workspaces funcionais dependem de B04.
