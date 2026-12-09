# Backend — Plataforma de Publicação de Livros

API responsável pelas regras de negócio da Plataforma de Publicação de Livros. Ela permite que visitantes consultem o catálogo, leitores e escritores gerenciem seus próprios favoritos e usuários do BackOffice administrem publicações. A aplicação cliente (frontend) é separada deste backend.

## Documentação da API

A documentação detalhada segue o modelo Diátaxis: [tutorial](./docs/tutoriais/primeira-publicacao.md), [guias práticos](./docs/guias-praticos.md), [referência](./docs/referencia-api.md) e [explicações](./docs/arquitetura-e-conceitos.md). Decisões arquiteturais estão registradas como [ADRs](./docs/adr/README.md).

## Tecnologias

- **Python 3.14 ou superior**
- **FastAPI** para criação da API REST e geração da documentação OpenAPI
- **SQLAlchemy** para persistência e consultas ao banco
- **Pillow** para validar, normalizar e salvar imagens enviadas
- **SQLite** para execução local e testes; **PostgreSQL** opcional no Docker Compose
- **JWT** para autenticação, **bcrypt** para hash de senhas e **pepper** via HMAC-SHA384
- **pytest** e **httpx** para testes

## O que está implementado

- Cadastro público de leitores e autenticação por login e senha.
- Perfis `LEITOR`, `ESCRITOR` e `BACKOFFICE`, com autorização aplicada nos endpoints.
- Criação do usuário inicial do BackOffice quando a aplicação inicia.
- Cadastro e gestão de usuários pelo BackOffice, incluindo promoção, despromoção, ativação, desativação e redefinição de senha.
- Cadastro e edição de livros, com controle de disponibilidade e associação ao escritor autor.
- Upload de 1 a 10 imagens por requisição, validação do conteúdo real e armazenamento em disco; cada livro exige no mínimo três imagens e persiste a URL e a ordem de cada imagem.
- Catálogo público de livros disponíveis, com filtros por nome e autor, paginação e autocomplete.
- Detalhes de publicações, listagem das obras do escritor autenticado (incluindo indisponíveis) e gestão de todas as obras pelo BackOffice.
- Inclusão, remoção e consulta de favoritos disponíveis para leitores e escritores autenticados; despublicar remove os favoritos associados.
- Testes automatizados para cadastro, autenticação, publicações, permissões e favoritos.

## Organização

```text
backend/
├── app/
│   ├── core/       # autenticação e segurança
│   ├── database/   # conexão, sessão e seed do BackOffice
│   ├── models/     # entidades e relacionamentos
│   ├── routers/    # endpoints da API
│   ├── schemas/    # validação de entrada e saída
│   └── services/   # lógica compartilhada entre rotas
├── tests/          # testes automatizados
├── database/       # migrações PostgreSQL e banco SQLite local
├── .env.example    # exemplo de variáveis de ambiente
└── pyproject.toml  # dependências e configuração do projeto
```

## Executar localmente

Pré-requisitos: Python 3.14+ e [uv](https://docs.astral.sh/uv/).

No terminal, a partir deste diretório (`backend/`):

```bash
uv sync
cp .env.example .env
uv run --env-file .env uvicorn app.main:app --reload
```

O servidor inicia por padrão em `http://127.0.0.1:8000`. A API não possui uma página de produto configurada na rota `/`; para explorar e testar os endpoints, use a documentação interativa do FastAPI:

- Swagger UI: <http://127.0.0.1:8000/docs>
- ReDoc: <http://127.0.0.1:8000/redoc>
- Especificação OpenAPI: <http://127.0.0.1:8000/openapi.json>

Na execução local, o `.env.example` usa SQLite em `database/library.sqlite3`; as tabelas são criadas automaticamente a partir dos modelos SQLAlchemy. O PostgreSQL continua disponível como opção no Docker Compose, onde os arquivos SQL versionados são aplicados. Em ambos os casos, o BackOffice inicial é incluído se o login configurado ainda não existir.

Para executar a API local usando PostgreSQL em vez do SQLite padrão, defina `DATABASE_URL` no `.env` como `postgresql+psycopg://library:library-dev-password@localhost:5431/library` e inicie o banco:

```bash
docker compose -f ../compose.yaml --env-file .env up -d db
```

### Executar com Docker Compose e PostgreSQL

Na raiz do repositório, execute:

```bash
docker compose --env-file backend/.env up --build
```

O Compose na raiz do repositório inicia PostgreSQL, API e frontend. A API fica disponível em `http://127.0.0.1:8000` e o frontend em `http://127.0.0.1:4200`. Em um volume PostgreSQL novo, o banco `library_test` é criado pelo script de inicialização. Para um volume existente, crie-o uma vez com `docker compose --env-file backend/.env exec db sh -c 'createdb -U "$POSTGRES_USER" library_test'`. O volume `book_images_data` mantém os arquivos enviados quando os containers são recriados. Para parar os serviços sem apagar os dados, execute `docker compose --env-file backend/.env down`. Evite `docker compose --env-file backend/.env down -v` se quiser preservar o banco e as imagens.

### Variáveis de ambiente

O arquivo `.env.example` contém valores de desenvolvimento. Copie-o para `.env` e ajuste os valores conforme necessário:

| Variável              | Uso                                    | Valor padrão                    |
| --------------------- | -------------------------------------- | ------------------------------- |
| `DATABASE_URL`        | URL SQLite ou PostgreSQL da aplicação    | `sqlite:///./database/library.sqlite3` |
| `TEST_DATABASE_URL`   | URL exclusiva dos testes                | `sqlite://` (SQLite em memória) |
| `POSTGRES_DB`         | Nome do banco PostgreSQL no Compose     | `library` |
| `POSTGRES_USER`       | Usuário PostgreSQL no Compose           | `library` |
| `POSTGRES_PASSWORD`   | Senha PostgreSQL no Compose             | `library-dev-password` |
| `UPLOAD_DIR`          | Diretório para os arquivos de imagem    | `./uploads`                     |
| `ENVIRONMENT`         | Ambiente de execução (`development`/`production`) | `development` |
| `SECRET_KEY`          | Chave de assinatura dos tokens JWT     | `troque-esta-chave-em-producao` |
| `PASSWORD_PEPPER`     | Pepper secreto usado antes do bcrypt   | `sua_chave_aleatoria_aqui`      |
| `AUTH_ALLOWED_ORIGINS`| Origens explícitas do frontend (separadas por vírgula) | `http://localhost:4200` |
| `AUTH_COOKIE_SECURE`  | Exige HTTPS para enviar o cookie       | `false` local; `true` em produção |
| `AUTH_COOKIE_SAMESITE`| Política SameSite (`lax`, `strict` ou `none`) | `lax` |
| `TRUSTED_PROXY_HEADERS`| Usa `X-Forwarded-For` para identificar o IP do cliente | `false` |
| `LOGIN_MAX_TENTATIVAS`| Tentativas de login por conta antes do bloqueio | `5` |
| `LOGIN_JANELA_SEGUNDOS`| Duração da janela de bloqueio do login | `900` (15 minutos) |
| `LOGIN_MAX_TENTATIVAS_IP`| Tentativas de login por IP antes do bloqueio | `30` |
| `REGISTER_MAX_CADASTROS`| Cadastros públicos por IP antes do bloqueio | `60` |
| `BACKOFFICE_LOGIN`    | Login do usuário inicial do BackOffice | `admin`                         |
| `BACKOFFICE_EMAIL`    | E-mail do usuário inicial              | `admin@livros.local`            |
| `BACKOFFICE_PASSWORD` | Senha do usuário inicial               | obrigatória em produção          |

O seed usa `BACKOFFICE_LOGIN=admin` e `BACKOFFICE_EMAIL=admin@livros.local` por padrão. Em desenvolvimento, se `BACKOFFICE_PASSWORD` não estiver definida, o código mantém o fallback `Admin123!`; o `.env.example` define um placeholder para essa variável, que deve ser substituído antes do uso. O Compose exige `BACKOFFICE_PASSWORD`. Em produção (`ENVIRONMENT=production`) a aplicação **não sobe** se `SECRET_KEY` ou `PASSWORD_PEPPER` tiverem menos de 32 caracteres, se forem iguais entre si, se `AUTH_COOKIE_SECURE` não estiver habilitado, se alguma origem não usar `https://` ou se `BACKOFFICE_PASSWORD` estiver ausente ou fraca.

`SECRET_KEY` e `PASSWORD_PEPPER` são obrigatórias para iniciar a aplicação. `DATABASE_URL` pode apontar para SQLite ou PostgreSQL; se não for definida, `base.py` monta a URL PostgreSQL usando `POSTGRES_USER`, `POSTGRES_PASSWORD` e `POSTGRES_DB`, com host `db`. O `.env.example` define SQLite para execução local; o Docker Compose fornece as variáveis PostgreSQL ao backend. Os testes usam SQLite em memória por padrão. Para testar com PostgreSQL, configure `TEST_DATABASE_URL` para um banco dedicado chamado `library_test`. Não use valores de exemplo em produção.

O cookie de sessão `access_token` é HttpOnly, tem escopo `/api` e expira após oito horas, junto com o JWT. Em produção, use HTTPS e `AUTH_COOKIE_SECURE=true`. `SameSite=Lax` é adequado para o frontend e a API hospedados no mesmo site (por exemplo, subdomínios do mesmo domínio). Se a hospedagem exigir sites distintos, configure `AUTH_COOKIE_SAMESITE=none` e `AUTH_COOKIE_SECURE=true`; a API recusa `SameSite=None` sem `Secure`. Configure `AUTH_ALLOWED_ORIGINS` com origens completas e confiáveis, sem `*`.

As operações autenticadas por cookie que alteram dados validam o cabeçalho `Origin` contra essa lista. `SameSite` é uma camada adicional, não substitui essa validação. O frontend usa `withCredentials` e não recebe nem armazena o JWT no JavaScript. O logout apaga o cookie no navegador, mas não revoga um JWT copiado; trocar ou redefinir a senha e desativar a conta incrementam a versão da credencial e invalidam os tokens existentes. Não há refresh token.

Conta inicial do BackOffice em desenvolvimento:

```text
login: admin
senha: valor de BACKOFFICE_PASSWORD no arquivo .env
```

O `.env.example` define `BACKOFFICE_PASSWORD=troque-esta-senha-em-producao`, que é somente um placeholder e deve ser substituído. Se a variável não estiver definida no ambiente de desenvolvimento, o fallback do seed é `Admin123!`. **Não use o fallback nem os valores de exemplo fora de desenvolvimento.** Para redefinir a senha do administrador em um banco existente (e encerrar as sessões abertas), execute a partir da pasta `backend/`:
>
> ```bash
> python scripts/reset_admin_password.py
> ```
>
> O script lê o `.env`, valida a nova senha contra a política de senha e
> incrementa a versão da credencial, invalidando os tokens já emitidos.

## Endpoints disponíveis

As rotas da API começam com `/api`. Endpoints protegidos usam o cookie HttpOnly criado pelo login. Clientes de API que já utilizam `Authorization: Bearer <token>` continuam aceitos pelo backend, mas o frontend Angular não acessa nem envia bearer token.

| Método   | Endpoint                          | Acesso              | Descrição                                                         |
| -------- | --------------------------------- | ------------------- | ----------------------------------------------------------------- |
| `POST`   | `/api/auth/register`              | Público             | Cadastra um leitor                                                |
| `POST`   | `/api/auth/login`                 | Público             | Autentica e configura o cookie HttpOnly                            |
| `GET`    | `/api/auth/me`                    | Autenticado          | Retorna os dados do usuário da sessão                              |
| `PATCH`  | `/api/auth/password`              | Autenticado          | Troca a própria senha e encerra as demais sessões                  |
| `GET`    | `/api/users/{user_id}`            | Público/Proprietário/BackOffice | Perfis inativos e BackOffice só são visíveis ao BackOffice |
| `GET`    | `/api/users/{user_id}/books`      | Público/Proprietário/BackOffice | Livros do perfil; perfis inativos e BackOffice só são visíveis ao BackOffice |
| `POST`   | `/api/auth/logout`                | Público              | Remove o cookie da sessão                                          |
| `GET`    | `/api/books`                      | Público             | Lista livros disponíveis; aceita `nome`, `autor`, `page` e `size` |
| `GET`    | `/api/books/autocomplete?q=termo` | Público             | Sugere livros disponíveis por nome ou autor                       |
| `GET`    | `/api/books/mine`                 | Escritor/BackOffice | Lista publicações próprias; o BackOffice pode consultar todas     |
| `GET`    | `/api/books/{book_id}`            | Público/Proprietário/BackOffice | Detalhes de livro; indisponíveis só para proprietário ou BackOffice |
| `POST`   | `/api/books/images`               | Escritor/BackOffice | Envia de 1 a 10 arquivos e retorna `caminho` e `ordem`            |
| `POST`   | `/api/books`                      | Escritor/BackOffice | Publica um livro com no mínimo três imagens                       |
| `PATCH`  | `/api/books/{book_id}`            | Escritor/BackOffice | Edita um livro; escritores só podem editar os próprios            |
| `POST`   | `/api/backoffice/escritores`      | BackOffice          | Cadastra um escritor                                              |
| `GET`    | `/api/backoffice/usuarios`        | BackOffice          | Lista usuários, com filtro opcional por perfil                    |
| `POST`   | `/api/backoffice/usuarios/{user_id}/promover` | BackOffice | Promove leitor ativo a escritor                                    |
| `POST`   | `/api/backoffice/usuarios/{user_id}/despromover` | BackOffice | Reverte escritor ativo para leitor                                |
| `PATCH`  | `/api/backoffice/usuarios/{user_id}/situacao` | BackOffice | Ativa ou desativa uma conta; não permite desativar a própria conta |
| `PATCH`  | `/api/backoffice/usuarios/{user_id}/senha` | BackOffice | Redefine a senha de uma conta e encerra as sessões dela            |
| `GET`    | `/api/favorites`                  | Leitor/Escritor     | Lista os livros favoritos do usuário autenticado                  |
| `PUT`    | `/api/favorites/{book_id}`        | Leitor/Escritor     | Adiciona um livro disponível aos favoritos                        |
| `DELETE` | `/api/favorites/{book_id}`        | Leitor/Escritor     | Remove um favorito                                                 |


O cadastro público cria usuários com perfil `LEITOR`; a criação de escritores e a alteração de perfis entre leitor e escritor são restritas ao BackOffice. O BackOffice também pode publicar livros para um escritor ativo, informando `id_usuario` ou `IDUsuario` no corpo da requisição. Escritores publicam para si mesmos.

As requisições JSON aceitam campos em `snake_case` e `PascalCase`; as respostas continuam em `snake_case`. No banco, tabelas e colunas seguem `PascalCase`, conforme o modelo do desafio.


## Testes

Execute os comandos abaixo no diretório `backend/`. Os testes usam SQLite em memória por padrão e não precisam iniciar o Docker:

```bash
uv sync
uv run --env-file .env.example python -m pytest -q
```

Para executar a suíte contra PostgreSQL, inicie o banco do Compose e configure `TEST_DATABASE_URL` para `library_test` no arquivo `.env`:

```bash
docker compose -f ../compose.yaml --env-file .env up -d db
uv run --env-file .env python -m pytest -q
```

O `conftest` só permite SQLite em memória ou PostgreSQL chamado `library_test`. A suíte apaga e recria as tabelas do banco de teste; nunca aponte `TEST_DATABASE_URL` para dados que queira preservar. Para rodar um teste específico, informe o caminho e o nome do teste:

```bash
uv run --env-file .env python -m pytest tests/test_users.py::test_app_lifespan_creates_tables_and_seeds_admin -q
```

## Decisões e limites atuais

- O backend é uma API REST; a documentação Swagger/ReDoc é a interface disponível para explorar seus recursos. A rota raiz `/` não tem uma página própria. Em produção (`ENVIRONMENT=production`) as rotas `/docs`, `/redoc` e `/openapi.json` ficam desabilitadas.
- SQLite é o banco padrão local: o startup cria as tabelas a partir dos modelos SQLAlchemy em `database/library.sqlite3`. Bancos SQLite antigos, com as tabelas legadas (`usuarios`, `livros`, ...), são migrados no startup para os nomes atuais em `PascalCase`, preservando os registros; quando as tabelas legada e atual já existem, os dados legados são copiados para a tabela atual e a antiga é preservada com o sufixo `_legacy`. Faça backup antes de atualizar um banco existente.
- PostgreSQL é uma opção de execução pelo Docker Compose. Nesse banco, os arquivos SQL versionados em [`database/migrations`](./database/migrations/) criam o esquema em bancos vazios. Em bancos existentes, o histórico é inicializado sem reaplicar essas criações, e tabelas e colunas legadas são migradas uma vez para os nomes singulares em `PascalCase`, preservando os registros. Faça backup antes de atualizar um banco existente.
- O CORS aceita as origens explícitas configuradas em `AUTH_ALLOWED_ORIGINS`; credenciais são permitidas sem wildcard de origem. O valor local padrão é `http://localhost:4200`.
- O upload aceita JPEG, PNG e WEBP, verifica o conteúdo do arquivo (não confia apenas no nome ou no MIME enviado), rejeita imagens animadas e regrava a imagem para remover metadados. O cadastro e a edição também validam que os caminhos informados correspondem a arquivos existentes no armazenamento e a extensões suportadas. O limite é 10 MiB por arquivo, 30 MiB e 50 megapixels por requisição, além de 25 megapixels por imagem.
- Os arquivos são armazenados em `UPLOAD_DIR` (por padrão `backend/uploads/` quando iniciado a partir do diretório `backend/`). No Compose, ficam no volume Docker `book_images_data`, separado do banco relacional.
- A tabela `ImagemLivro` guarda apenas a referência (`Caminho`) e a ordem (`Ordem`); o binário fica no sistema de arquivos. Isso evita inserir arquivos grandes no banco e permite servir o conteúdo pela rota estática `/media`. Para uma implantação com várias instâncias ou armazenamento distribuído, um serviço de objetos como S3 seria mais apropriado do que disco local.
- Datas são geradas em UTC e armazenadas sem informação de fuso para manter compatibilidade com as colunas existentes.
- A configuração inicial é destinada ao desenvolvimento local. Em produção, configure credenciais e `SECRET_KEY` seguros e apropriados ao ambiente.

## Segurança

As proteções implementadas na API:

| Proteção | Onde | Comportamento |
| -------- | ---- | ------------- |
| Senhas com hash | `app/core/security.py` | bcrypt (12 rounds) sobre um HMAC-SHA384 com `PASSWORD_PEPPER`; hashes antigos (bcrypt sem pepper) são aceitos uma única vez e regravados no formato atual no primeiro login bem-sucedido |
| Política de senha | `app/core/password_policy.py` | Mínimo de 8 caracteres, ao menos uma letra e um número e rejeição de senhas comuns |
| Bloqueio de força bruta | `app/core/rate_limit.py` | 5 tentativas por conta e 30 por IP a cada 15 minutos; resposta `429` com `Retry-After` |
| Proteção contra enumeração de usuários | `app/routers/auth_router.py` | O login executa a mesma quantidade de verificações bcrypt para usuários existentes e inexistentes, evitando diferença de tempo |
| Validação de `Origin` (CSRF) | `app/core/security.py` | Operações que alteram dados autenticadas por cookie exigem `Origin` na lista permitida; requisições sem `Origin` são recusadas |
| Cookie de sessão | `app/routers/auth_router.py` | `HttpOnly`, `SameSite`, escopo `/api` e `Secure` obrigatório em produção |
| Token JWT | `app/core/security.py` | `HS256` com `iss`, `aud`, `exp`, `iat`, `jti` e `ver`; tokens sem assinatura ou de outra origem são recusados |
| Revogação de sessões | `app/models/user.py` | A coluna `CredencialVersao` é incrementada ao trocar a senha, desativar a conta ou redefinir a senha, invalidando os tokens anteriores |
| Autorização por perfil | `app/routers/` | Cada endpoint valida o perfil no servidor; o frontend apenas oculta ações |
| Dados privados | `app/routers/user_router.py` | Perfis públicos não expõem e-mail, login nem situação da conta |
| Cabeçalhos de segurança | `app/core/security_headers.py` | `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, `Content-Security-Policy` e HSTS quando o cookie é `Secure` |
| Upload de imagens | `app/services/image_storage.py` | O arquivo é decodificado e regravado (removendo metadados), o que impede o envio de conteúdo executável; caminhos são validados contra travessia de diretório |
| Cache de respostas de autenticação | `app/routers/auth_router.py` | `Cache-Control: no-store` nas respostas de login, perfil e troca de senha |

Limites conhecidos:

- O limitador de tentativas vive na memória do processo. Com várias réplicas da API, use um armazenamento compartilhado (Redis) para aplicar o limite globalmente.
- Não há refresh token: um token copiado continua válido até a expiração (8 horas) ou até que a credencial seja trocada.
- A documentação interativa fica disponível em desenvolvimento; desabilite-a em produção.
