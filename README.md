# ReqAI

ReqAI ajuda equipes a organizar requisitos e receber propostas de melhoria. A saída de IA é sempre uma sugestão para revisão humana. O repositório inclui autenticação, workspaces compartilhados, projetos, histórias versionadas e análise ligada à versão selecionada.

## Pré-requisitos

- Docker Desktop com Docker Compose v2 para executar web, API e PostgreSQL em containers.
- Python 3.13 e `uv` 0.11.8 para executar e testar a API diretamente no host.
- Node.js 22 e npm para executar e testar o frontend diretamente no host.
- Um projeto Supabase Auth configurado para habilitar login/cadastro interativo. Nenhuma credencial Supabase ou Gemini é necessária para os testes do backend.

## Executar localmente com Docker Compose

Na raiz do repositório:

```sh
cp .env.example .env
cp apps/api/.env.example apps/api/.env
```

Para usar a tela de login, configure os valores abaixo:

- Em `.env`, defina `NEXT_PUBLIC_SUPABASE_URL` e `NEXT_PUBLIC_SUPABASE_ANON_KEY` com a URL e a chave pública do projeto Supabase, além de `NEXT_PUBLIC_API_BASE_URL` se a porta da API mudar.
- Em `apps/api/.env`, configure `SUPABASE_JWT_ISSUER`, `SUPABASE_JWKS_URL` e `SUPABASE_JWT_AUDIENCE` para o mesmo projeto. Se o projeto ainda usar assinatura HS256, `SUPABASE_JWT_SECRET` é exclusivamente server-side e nunca deve ser copiado para o frontend.
- Mantenha `LLM_MODE=fake` para desenvolvimento e testes. A interface marcará os resultados do provider determinístico como fake; eles não avaliam o conteúdo da história e não consomem a quota diária do Gemini.

Suba os serviços:

```sh
docker compose up --build --detach
```

No Compose de desenvolvimento, a API aplica as migrations pendentes antes de iniciar o Uvicorn, e o frontend aguarda a API ficar saudável. Para conferir a revisão aplicada, rode `docker compose run --rm api uv run alembic current`.

Verifique os endpoints:

```sh
curl http://localhost:8000/healthz
curl http://localhost:8000/readyz
```

A aplicação web fica em [http://localhost:3000](http://localhost:3000), a API em [http://localhost:8000](http://localhost:8000) e o OpenAPI em [http://localhost:8000/docs](http://localhost:8000/docs). `/healthz` indica que o processo está vivo; `/readyz` confirma conexão com PostgreSQL. O comando de inicialização aplica todas as migrations disponíveis, incluindo workspaces, projetos e versões, antes de aceitar requisições.

Depois de entrar, selecione um workspace na navegação e abra **Projetos** para cadastrar contexto de negócio e histórias. Editar uma história cria uma nova versão. No detalhe da história, selecione a versão e use **Analisar história**; a análise, quando feita, fica vinculada a esse snapshot. OWNER pode excluir logicamente um projeto, que sai das listagens enquanto requisitos e versões ficam preservados.

Os valores de PostgreSQL e portas do Compose podem ser alterados em `.env`. O banco usa volume persistente `reqai-postgres-data`; para parar os serviços sem apagar os dados, rode `docker compose down`. Não use `down --volumes` se quiser preservar o banco local.

## Executar serviços diretamente no host

Inicie apenas PostgreSQL pelo Compose e configure a API para usar `localhost`:

```sh
docker compose up --detach postgres
cd apps/api
cp .env.example .env
uv sync --all-groups
uv run alembic upgrade head
uv run uvicorn reqai.main:app --reload --app-dir src
```

Em outro terminal:

```sh
cd apps/web
cp .env.example .env.local
npm ci
npm run dev
```

O `DATABASE_URL` do exemplo da API aponta para PostgreSQL local. Para os testes de integração, use um banco descartável separado e informe `TEST_DATABASE_URL`; os testes de integração recriam o schema e apagam todas as tabelas desse banco.

## Testes e verificações

API, em `apps/api`:

```sh
uv sync --all-groups
uv run ruff check src tests migrations
uv run pytest tests/unit
TEST_DATABASE_URL='postgresql+psycopg://reqai:local-dev-only@localhost:5432/reqai_test' uv run pytest
```

Antes do teste de integração, crie um banco PostgreSQL isolado chamado `reqai_test` com as credenciais da URL. Os testes não usam SQLite. A migração pode ser verificada do zero em banco vazio com `uv run alembic upgrade head`.

Quando `apps/api/uv.lock` ainda não existir, `uv sync` resolve as dependências e o gera; mantenha esse arquivo versionado para fixar as versões usadas pelos builds seguintes.

Frontend, em `apps/web`:

```sh
npm ci
npm run lint
npm run typecheck
npm run test
npm run build
```

O workflow `.github/workflows/ci.yml` executa lint, typecheck, testes, migração PostgreSQL e build web com fake e chaves exclusivas de teste. Não precisa de chave Gemini nem chama a API externa.

## Configuração e segurança

- `.env.example`, `apps/api/.env.example` e `apps/web/.env.example` usam placeholders externos e credenciais exclusivas para PostgreSQL local. Não os substitua por segredos reais.
- Arquivos `.env` reais são ignorados pelo Git. A chave pública Supabase pode estar no bundle web; service-role key, segredo JWT HS256, senha do banco e `GEMINI_API_KEY` permanecem somente no servidor. Configure a chave apenas em `apps/api/.env`, nunca em variável `NEXT_PUBLIC_*`.
- O backend valida assinatura, issuer, audience e expiração do bearer JWT antes de sincronizar o subject e o e-mail normalizado em `users`. Sem configuração JWT, `/v1/me` falha de forma fechada com 503.
- No modo `fake`, nenhum dado é enviado ao Gemini. A interface usa a API e marca o resultado determinístico como fake; ele não representa resultado científico nem análise real.
- Para configurar o adaptador sem realizar chamada, defina `GEMINI_API_KEY` e `GEMINI_MODEL=gemini-3.5-flash-lite` somente em `apps/api/.env`. Para execução direta no host, defina também `LLM_MODE=gemini` nesse arquivo; no Docker Compose, `LLM_MODE` vem do `.env` da raiz e sobrescreve o valor do arquivo da API. O modelo padrão é configurável. A documentação oficial informa suporte a Structured Outputs e tokens sem custo no tier gratuito, mas quotas são por projeto e conteúdo do tier gratuito pode ser usado para melhoria dos produtos. Confira acesso, limites e termos antes de habilitar chamadas reais.
- CORS é restrito por configuração. Não habilite dados reais ou chamadas reais sem autorização do limite e da política de dados.

## Fluxo de análise

A API persiste a execução e, quando usa Gemini, reserva uma quota diária antes de chamar o serviço externo. O provider fake local não consome essa quota. A mesma chave `Idempotency-Key` evita duplicação após uma falha de conexão; uma nova tentativa explícita após uma execução terminal cria nova análise. Resultados e falhas ficam associados à versão selecionada e são acessíveis apenas enquanto o usuário pertence ao workspace. Timeout, rate limit e erro de provider aparecem no resultado, sem fallback automático para fake.

Para habilitar o provider real no Docker Compose, configure `LLM_MODE=gemini` no `.env` da raiz e `GEMINI_API_KEY`, `GEMINI_MODEL`, `MAX_CALLS_PER_DAY`, `MAX_OUTPUT_TOKENS` e `ANALYSIS_TIMEOUT_SECONDS` em `apps/api/.env`. Executando a API diretamente, essas variáveis podem ficar em `apps/api/.env`. A API chama Gemini apenas quando alguém aciona a análise. Não habilite isso sem chave, quota e política de dados autorizadas; envie somente conteúdo sintético ou autorizado.

## Demo sintética: CNPJ Alfanumérico

O seed prepara um workspace, o projeto **CNPJ Alfanumérico** e uma história de exemplo para uma conta local já autenticada. O contexto explica o formato de 14 posições (12 alfanuméricas e dois dígitos verificadores numéricos), com base na [documentação técnica da Receita Federal](https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/documentos-tecnicos/cnpj). O texto é fictício e não inclui CNPJ real, dados de empresa ou algoritmo de validação.

1. Configure e inicie o ReqAI local com `LLM_MODE=fake` (no `.env` raiz para Compose ou em `apps/api/.env` para execução no host); o seed recusa ambiente de produção, banco remoto e provider real.
2. Entre pela interface e abra **Workspaces** para a API registrar a identidade autenticada.
3. Na raiz do repositório, prepare os dados usando o e-mail da conta já registrada:

   ```sh
   uv run --project apps/api python -m reqai.infrastructure.demo_seed --email pessoa@exemplo.com
   ```

   Em Docker Compose, execute o mesmo módulo no container da API:

   ```sh
   docker compose up --build --detach api
   docker compose exec api uv run python -m reqai.infrastructure.demo_seed --email pessoa@exemplo.com
   ```

4. Atualize a lista de workspaces, abra **CNPJ Alfanumérico** e analise a história. O resultado ficará marcado como fake; ele serve para demonstrar telas e fluxo, não como evidência de qualidade do modelo.
5. Refine a história manualmente, salve para criar outra versão, reanalise e consulte o histórico das duas execuções.

O comando é idempotente e não apaga nem substitui dados existentes. Se já houver conteúdo diferente nos IDs reservados para a demo, ele interrompe sem sobrescrever. Análises são iniciadas somente por ação explícita na interface.

## Escopo atual e próximos passos

B01–B09 cobrem autenticação, workspaces compartilhados, projetos e histórias versionadas, análise por versão, refinamento manual, histórico e reanálise. B08 fornece o executor e as métricas acadêmicas; B10 registrou o piloto real e mantém a avaliação semântica humana pendente. B11 concentra gates, correções e demo local. Configure um projeto Supabase para validar o login interativo. O modo Gemini real requer chave, modelo, limites e política de dados aprovados.

