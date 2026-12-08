# B01 — Inicialização do monorepo ReqAI

> Nota posterior: esta spec registra o escopo original de B01. As referências históricas ao provedor OpenAI foram substituídas para configuração e implementação pela decisão B06 em [B06-gemini-provider-migration.md](B06-gemini-provider-migration.md); nenhuma chave OpenAI deve ser configurada.

- Status: em implementação
- Prioridade/dependência: P0; sem dependências no backlog
- RF/T/S relacionados: RF-01/T01 (fundação de autenticação); preparação para RF-05–10, RF-22/23; S01 futuro
- Objetivo e contexto: criar uma base local e reproduzível para as frentes seguintes da sprint, com API, frontend, PostgreSQL, autenticação, fake de LLM e integração contínua. A inspeção de 04/12/2026 encontrou somente instruções e documentação: não há código, manifests, testes, diretórios de aplicação ou repositório Git inicializado. `git status` não foi possível porque a raiz não contém `.git`.

## Escopo

### Dentro

- Estruturar um monorepo com `apps/api`, `apps/web`, `research`, `docs` e `.github/workflows`.
- Inicializar FastAPI e Next.js com TypeScript, Tailwind CSS e configuração de shadcn/ui. Incluir somente a tela mínima de login/logout necessária para validar a integração de identidade; as demais telas continuam com B03.
- Configurar API em `apps/api/src/reqai/{api/v1,application,domain,infrastructure}` e manter dependências apontando para dentro: domínio sem FastAPI, ORM ou SDK; infraestrutura implementa adaptadores.
- Configurar PostgreSQL local em Docker Compose, SQLAlchemy, Alembic e uma migração inicial de identidade para persistir o subject verificado do JWT e e-mail normalizado, conforme `DATA_MODEL.md`. Não criar tabelas de workspaces, projetos, requisitos ou análises antes das respectivas tarefas.
- Integrar o frontend ao Supabase Auth e validar JWT no backend (assinatura, issuer, audience e expiração conforme a configuração do projeto). Expor `GET /v1/me` para validar a identidade e sincronizar o registro mínimo de usuário.
- Definir uma porta de provedor de análise e um fake determinístico selecionado por `LLM_MODE=fake`. O fake não acessa rede nem OpenAI, identifica claramente sua natureza e serve a testes/desenvolvimento. A seleção de provider fica no composition root; nenhum endpoint de análise faz parte de B01.
- Criar exemplos de configuração separados para Compose, API e web, com valores locais fictícios e sem credenciais reais.
- Criar workflow GitHub Actions com lint, typecheck, testes e build aplicáveis; usar PostgreSQL isolado e fake no CI, sem chamadas pagas.
- Criar testes iniciais para configuração, health/readiness, migração/conexão, JWT válido/inválido/expirado, `/v1/me`, comportamento determinístico do fake e smoke do frontend.
- Documentar pré-requisitos, configuração, migrações, execução local, testes, variáveis de ambiente e limitações no README da raiz.

### Fora

- Workspaces, memberships, autorização por tenant, CRUD de projetos/requisitos, versionamento e histórico (B04/B05).
- Endpoint/fluxo de análise, prompt, schema completo de resposta, quotas e integração real com OpenAI (B06). A chave e o modelo permanecem opcionais e sem uso em B01.
- Dataset, CLI e avaliação do piloto (B02/B08), telas além do login mínimo (B03/B07), deploy público, filas, workers, RAG, microserviços e recursos P1/P2.
- Executar migrações em produção, chamadas pagas, provisionar contas/projetos externos ou inserir dados pessoais reais.

## Decisões técnicas propostas

1. **Monorepo sem acoplamento de toolchains.** API usa Python 3.13 e `uv` 0.11.8; web usa Node 22, npm, Next.js 16.5, React 19.2, TypeScript e Tailwind CSS 4. Dependências web estão travadas em `apps/web/package-lock.json`. O `uv.lock` ainda não foi gerado por restrição de resolução do índice PyPI no ambiente desta sessão.
2. **API modular.** A borda HTTP converte DTOs e chama aplicação; aplicação coordena casos de uso/portas; domínio contém regras puras; infraestrutura contém SQLAlchemy, autenticação externa, banco e provedores. B01 implementa somente health/readiness e identidade mínima. SQLAlchemy síncrono é usado em rotas síncronas executadas pelo thread pool do FastAPI.
3. **Banco.** SQLAlchemy 2 com driver psycopg 3 e Alembic contra PostgreSQL. Compose fornece o banco local; migrações são explícitas e executadas antes do uso, nunca automaticamente no startup da aplicação. Integração de persistência é testada em PostgreSQL, não substituída por SQLite.
4. **Autenticação.** Supabase Auth fornece login/logout no browser; API verifica o bearer token em toda rota privada. O cliente recebe somente URL e chave pública do Supabase. Não há modo de autenticação fake nem bypass de verificação. O projeto Supabase e o modo de assinatura aceito serão configurados conforme o ambiente real.
5. **Provedor fake.** Implementar contrato mínimo na aplicação e adaptador determinístico em infraestrutura, sem SDK OpenAI nesta tarefa. `LLM_MODE=fake` é o padrão; selecionar `openai` em B01 deve falhar de forma explícita, pois o adaptador real pertence a B06.
6. **Ambiente local.** Compose executa web, API e PostgreSQL com health checks e portas configuráveis (padrões propostos: 3000, 8000 e 5432). O serviço Supabase Auth não será empacotado no Compose; o login interativo exige URL/chave de um projeto Supabase configurado. O backend e testes podem validar JWT com chaves de teste sem acessar esse projeto.
7. **CI.** GitHub Actions roda em pull requests e pushes à branch principal; usa fake, chaves de teste e serviço PostgreSQL efêmero. Não requer segredo OpenAI ou credencial de produção.

## Estrutura de diretórios prevista

```text
.
├── .github/workflows/ci.yml
├── .gitignore
├── .dockerignore
├── .env.example
├── docker-compose.yml
├── README.md
├── apps/
│   ├── api/
│   │   ├── .env.example
│   │   ├── alembic.ini
│   │   ├── migrations/
│   │   ├── pyproject.toml
│   │   ├── uv.lock
│   │   ├── src/reqai/
│   │   │   ├── api/v1/          # rotas health e me, DTOs/dependências HTTP
│   │   │   ├── application/     # portas e sincronização mínima de identidade
│   │   │   ├── domain/          # identidade/contratos sem dependência externa
│   │   │   └── infrastructure/  # settings, JWT, SQLAlchemy e fake LLM
│   │   └── tests/{unit,integration}/
│   └── web/
│       ├── .env.example
│       ├── package.json
│       ├── package-lock.json
│       ├── components/ui/       # componentes shadcn necessários à tela mínima
│       ├── app/                 # layout, login e rotas iniciais
│       ├── features/auth/
│       ├── lib/{api,supabase}/
│       └── tests/
├── research/
│   ├── datasets/{dev,test}/
│   ├── annotations/
│   ├── experiments/
│   └── results/
└── docs/
    └── specs/B01-project-bootstrap.md
```

Diretórios de pesquisa serão apenas preparados para B02/B08; nenhum dataset ou experimento é criado em B01. `docs/` mantém os documentos normativos atuais.

## Dependências previstas

- **API runtime:** FastAPI, Uvicorn, Pydantic Settings, SQLAlchemy 2, driver PostgreSQL compatível com o modo síncrono/assíncrono escolhido, Alembic e biblioteca JWT com suporte criptográfico/JWKS quando necessário. Não instalar o SDK OpenAI nesta tarefa.
- **API desenvolvimento/testes:** pytest, suporte async se necessário, HTTPX e Ruff. Testes de integração usam PostgreSQL isolado. A implementação deve escolher um único modo de acesso ao banco e documentá-lo, sem misturar drivers ou bloquear o event loop.
- **Web runtime:** Next.js, React, TypeScript, Tailwind CSS, `@supabase/supabase-js` e os componentes shadcn/ui mínimos para login. Manter TypeScript em modo estrito.
- **Web desenvolvimento/testes:** ESLint, TypeScript, Vitest e Testing Library para teste inicial da tela/estado de autenticação; build Next.js no CI.
- Dependências serão travadas nos arquivos de lock. Não adicionar bibliotecas de analytics, UI ou infraestrutura sem uso em B01.

## Variáveis de ambiente e limites

- Raiz `.env.example`: valores locais para nome/usuário/senha de PostgreSQL, portas, DSN interno do Compose e variáveis públicas do web. Senha de exemplo é somente local; `.env` fica ignorado pelo Git.
- `apps/api/.env.example`: `DATABASE_URL`, configuração de issuer/audience/JWKS do Supabase, origens CORS, `LLM_MODE=fake`, limites/deadline já previstos pela arquitetura e campos futuros `GEMINI_API_KEY`/`GEMINI_MODEL` vazios. A API não deve registrar valores secretos.
- `apps/web/.env.example`: `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY` e base URL da API. Não incluir service-role key, senha do banco ou chave OpenAI em variáveis `NEXT_PUBLIC_*`.
- Exemplos devem usar placeholders não funcionais; `.gitignore` cobre `.env`, `.env.*` reais e exceções explícitas para os arquivos `.env.example`.
- Sem configuração autorizada de provedor, a aplicação permanece em fake. B01 não envia dados à OpenAI e não calcula custo real.

## Contrato e dados

- `GET /healthz`: processo vivo, sem divulgar configuração.
- `GET /readyz`: readiness dependente de conexão válida ao PostgreSQL; resposta sem DSN, segredo ou detalhes internos.
- `GET /v1/me`: requer bearer JWT válido; retorna o subject e dados mínimos do usuário autenticado. Token ausente, inválido, expirado ou incompatível com issuer/audience retorna 401 sanitizado. Essa rota não presume membership e não concede acesso a recursos.
- Migração inicial cria somente `users` com `id` igual ao subject verificado, `email_normalized` único e `created_at`, de acordo com `DATA_MODEL.md`. Sincronização ocorre apenas após validação do token e em transação; não persiste token nem claims desnecessárias.
- Não alterar os contratos de projetos, requisitos e análises documentados em `API_CONTRACT.md`; consumidores desses contratos serão implementados nas tarefas correspondentes.

## Critérios de aceite

1. Dado um clone limpo com pré-requisitos e arquivos `.env` preenchidos a partir dos exemplos, quando a pessoa executa os passos do README, então web, API e PostgreSQL iniciam localmente sem chave OpenAI.
2. Dado PostgreSQL vazio, quando a migração documentada é aplicada, então a estrutura inicial é criada e `/readyz` confirma conexão; uma segunda execução da migração não corrompe o banco.
3. Dado um JWT Supabase válido, quando `/v1/me` é chamado, então retorna a identidade verificada e sincroniza o registro mínimo; sem token, com assinatura inválida ou token expirado, retorna 401 sem dados sensíveis.
4. Dado `LLM_MODE=fake`, quando o fake recebe o mesmo snapshot duas vezes, então produz a mesma resposta marcada como fake, sem rede ou OpenAI; se `LLM_MODE=openai` for configurado antes de B06, inicialização falha explicitamente.
5. Dado o workflow de CI sem credenciais externas, quando os checks rodam, então lint, typecheck, testes iniciais, build web, migração/testes PostgreSQL e validação do Compose passam usando fake; nenhuma chamada paga é realizada.
6. Dado os arquivos de ambiente reais, quando se verifica o conteúdo versionado e o bundle web, então não há credenciais de banco/OpenAI nem service-role key; somente valores públicos Supabase necessários ao browser podem chegar ao frontend.
7. README explica pré-requisitos, cópia/configuração de cada `.env.example`, subida/health checks, migração, testes e falhas comuns. A inicialização não executa migração automaticamente nem cria endpoints de negócio.

## Plano de implementação

1. Criar estrutura, manifests e lockfiles, `.gitignore`/`.dockerignore`, configuração estrita de lint/typecheck e skeleton dos diretórios documentados.
2. Implementar settings validados, app FastAPI, endpoints health/readiness, conexão SQLAlchemy, configuração Alembic e migração inicial `users`.
3. Implementar validação do JWT Supabase e `GET /v1/me`; adicionar testes de token ausente, inválido, expirado e válido, persistência e readiness com PostgreSQL.
4. Implementar porta de provedor e fake determinístico; testar repetibilidade, marcador fake e ausência de chamadas de rede.
5. Inicializar Next.js/Tailwind/shadcn, configurar cliente Supabase e tela mínima de login/logout com sessão local; integrar token com `/v1/me` e cobrir estados básicos com testes de componente.
6. Criar Dockerfiles e Compose para web/API/PostgreSQL, exemplos de ambiente e health checks; manter Auth externo configurável e migração explícita.
7. Configurar workflow CI com PostgreSQL temporário, chaves JWT exclusivamente de teste e `LLM_MODE=fake`; falhar se checks/build/migração falharem.
8. Escrever README com comandos efetivamente implementados; executar os gates do CI localmente quando disponíveis, revisar diff, segredos e fronteiras de camada. Atualizar B01 no backlog somente depois de evidência de aceite.

## Pendências para implementação

- URL, configuração de assinatura e credenciais públicas do projeto Supabase de desenvolvimento ainda não foram informadas; confirmar configuração sem versionar credenciais.
- Python 3.13, uv 0.11.8, Node 22 e as dependências web estão selecionados; falta travar a resolução Python em `uv.lock`.
- Gerar e versionar `apps/api/uv.lock` assim que a resolução PyPI estiver disponível; definir a estratégia de cache/refresh JWKS conforme a configuração real do Supabase.
- Não há `.git` no estado inspecionado; inicialização do Git/branch padrão depende da configuração do repositório pelo responsável e não é pré-condição para produzir esta especificação.

## Evidências da implementação

- `npm run lint`, `npm run typecheck`, `npm run test` (1 teste) e `npm run build` passaram; `npm audit` reportou 0 vulnerabilidades após atualizar Next.js/Vitest/PostCSS.
- `ruff check src tests migrations` e um smoke do fake determinístico passaram.
- `docker compose --env-file .env.example -f docker-compose.yml config --quiet` passou.
- `python3.13 -m compileall -q apps/api/src apps/api/tests apps/api/migrations` passou como verificação de sintaxe.
- `uv lock --python 3.13` não concluiu: o processo `uv` não conseguiu resolver/acessar `pypi.org`; `uv.lock` não foi produzido. Os testes Pytest da API não foram executados porque as dependências Python não puderam ser instaladas.
- `docker compose ... up -d postgres` não conseguiu acessar `/Users/lidiagaldino/.docker/run/docker.sock`; migração, readiness PostgreSQL e testes de integração continuam sem evidência local.
- Login com um projeto Supabase real não foi validado; URL/chaves não foram fornecidas. Nenhuma chamada OpenAI foi feita.
