# Backend — Plataforma de Publicação de Livros

API responsável pelas regras de negócio da Plataforma de Publicação de Livros. Ela permite que visitantes consultem o catálogo, leitores gerenciem favoritos e escritores e usuários do BackOffice administrem publicações. A aplicação cliente (frontend) é separada deste backend.

## Documentação da API

A documentação detalhada segue o modelo Diátaxis: [tutorial](./docs/tutoriais/primeira-publicacao.md), [guias práticos](./docs/guias-praticos.md), [referência](./docs/referencia-api.md) e [explicações](./docs/arquitetura-e-conceitos.md). Decisões arquiteturais estão registradas como [ADRs](./docs/adr/README.md).

## Tecnologias

- **Python 3.14 ou superior**
- **FastAPI** para criação da API REST e geração da documentação OpenAPI
- **SQLAlchemy** para persistência e consultas ao banco
- **Pillow** para validar, normalizar e salvar imagens enviadas
- **PostgreSQL** para execução da API e testes
- **JWT** para autenticação, **bcrypt** para hash de senhas e **pepper** via HMAC-SHA384
- **pytest** e **httpx** para testes

## O que está implementado

- Cadastro público de leitores e autenticação por login e senha.
- Perfis `LEITOR`, `ESCRITOR` e `BACKOFFICE`, com autorização aplicada nos endpoints.
- Criação do usuário inicial do BackOffice quando a aplicação inicia.
- Cadastro e gestão de usuários pelo BackOffice, incluindo promoção de leitores ativos a escritores.
- Cadastro e edição de livros, com controle de disponibilidade e associação ao escritor autor.
- Upload de 1 a 10 imagens por requisição, validação do conteúdo real e armazenamento em disco; cada livro exige no mínimo três imagens e persiste a URL e a ordem de cada imagem.
- Catálogo público de livros disponíveis, com filtros por nome e autor, paginação e autocomplete.
- Detalhes de publicações, listagem das obras do escritor autenticado (incluindo indisponíveis) e gestão de todas as obras pelo BackOffice.
- Inclusão, remoção e consulta de favoritos disponíveis para leitores autenticados; despublicar remove os favoritos associados.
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
├── database/       # migrações e inicialização do PostgreSQL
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

Na inicialização, as tabelas são criadas automaticamente e o BackOffice inicial é incluído se o login configurado ainda não existir. Embora o desafio exija SQLite e ofereça PostgreSQL como diferencial opcional, este projeto escolhe PostgreSQL; `library` é reservado para a API e `library_test` para testes.

Para iniciar o PostgreSQL localmente antes de rodar a API:

```bash
docker compose up -d db
```

### Executar com Docker Compose e PostgreSQL

```bash
docker compose up --build
```

O Compose inicia o PostgreSQL e a API; a API fica disponível em `http://127.0.0.1:8000`. Em um volume PostgreSQL novo, o banco `library_test` é criado pelo script de inicialização. Para um volume existente, crie-o uma vez com `docker compose exec db sh -c 'createdb -U "$POSTGRES_USER" library_test'`. O volume `book_images_data` mantém os arquivos enviados quando os containers são recriados. Para parar os serviços sem apagar os dados, execute `docker compose down`. Evite `docker compose down -v` se quiser preservar o banco e as imagens.

### Variáveis de ambiente

O arquivo `.env.example` contém valores de desenvolvimento. Copie-o para `.env` e ajuste os valores conforme necessário:

| Variável              | Uso                                    | Valor padrão                    |
| --------------------- | -------------------------------------- | ------------------------------- |
| `DATABASE_URL`        | URL do banco da aplicação (produção)    | `...@localhost:5431/library`    |
| `TEST_DATABASE_URL`   | URL exclusiva dos testes                | `...@localhost:5431/library_test` |
| `UPLOAD_DIR`          | Diretório para os arquivos de imagem    | `./uploads`                     |
| `SECRET_KEY`          | Chave de assinatura dos tokens JWT     | `troque-esta-chave-em-producao` |
| `PASSWORD_PEPPER`     | Pepper secreto usado antes do bcrypt   | `sua_chave_aleatoria_aqui`      |
| `AUTH_ALLOWED_ORIGINS`| Origens explícitas do frontend (separadas por vírgula) | `http://localhost:4200` |
| `AUTH_COOKIE_SECURE`  | Exige HTTPS para enviar o cookie       | `false` local; `true` em produção |
| `AUTH_COOKIE_SAMESITE`| Política SameSite (`lax`, `strict` ou `none`) | `lax` |
| `BACKOFFICE_LOGIN`    | Login do usuário inicial do BackOffice | `admin`                         |
| `BACKOFFICE_EMAIL`    | E-mail do usuário inicial              | `admin@livros.local`            |
| `BACKOFFICE_PASSWORD` | Senha do usuário inicial               | `Admin123!`                     |

O código de seed usa os valores padrão indicados se as variáveis do BackOffice não forem definidas. `DATABASE_URL`, `SECRET_KEY` e `PASSWORD_PEPPER` são obrigatórias para iniciar a aplicação. `DATABASE_URL` deve apontar para PostgreSQL. O Docker Compose configura a URL do banco `library`; localmente, use os valores PostgreSQL de desenvolvimento do exemplo. Altere todas essas credenciais e configure uma chave secreta própria fora de ambientes locais; não use os valores de exemplo em produção.

O cookie de sessão `access_token` é HttpOnly, tem escopo `/api` e expira após oito horas, junto com o JWT. Em produção, use HTTPS e `AUTH_COOKIE_SECURE=true`. `SameSite=Lax` é adequado para o frontend e a API hospedados no mesmo site (por exemplo, subdomínios do mesmo domínio). Se a hospedagem exigir sites distintos, configure `AUTH_COOKIE_SAMESITE=none` e `AUTH_COOKIE_SECURE=true`; a API recusa `SameSite=None` sem `Secure`. Configure `AUTH_ALLOWED_ORIGINS` com origens completas e confiáveis, sem `*`.

As operações autenticadas por cookie que alteram dados validam o cabeçalho `Origin` contra essa lista. `SameSite` é uma camada adicional, não substitui essa validação. O frontend usa `withCredentials` e não recebe nem armazena o JWT no JavaScript. O logout apaga o cookie no navegador; como a sessão usa JWT sem estado no servidor, um token que tenha sido copiado continua válido até expirar. Não há refresh token.

Credenciais locais padrão:

```text
login: admin
senha: Admin123!
```

## Endpoints disponíveis

As rotas da API começam com `/api`. Endpoints protegidos usam o cookie HttpOnly criado pelo login. Clientes de API que já utilizam `Authorization: Bearer <token>` continuam aceitos pelo backend, mas o frontend Angular não acessa nem envia bearer token.

| Método   | Endpoint                          | Acesso              | Descrição                                                         |
| -------- | --------------------------------- | ------------------- | ----------------------------------------------------------------- |
| `POST`   | `/api/auth/register`              | Público             | Cadastra um leitor                                                |
| `POST`   | `/api/auth/login`                 | Público             | Autentica e configura o cookie HttpOnly                            |
| `GET`    | `/api/auth/me`                    | Autenticado          | Retorna os dados do usuário da sessão                              |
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
| `GET`    | `/api/favorites`                  | Leitor              | Lista os livros favoritos do leitor autenticado                   |
| `PUT`    | `/api/favorites/{book_id}`        | Leitor              | Adiciona um livro disponível aos favoritos                        |
| `DELETE` | `/api/favorites/{book_id}`        | Leitor              | Remove um livro dos favoritos                                     |

<<<<<<< HEAD

O cadastro público cria usuários com perfil `LEITOR`; a criação de escritores é restrita ao BackOffice. O BackOffice também pode publicar livros para um escritor ativo, informando `id_usuario` ou `IDUsuario` no corpo da requisição. Escritores publicam para si mesmos.

As requisições JSON aceitam campos em `snake_case` e `PascalCase`; as respostas continuam em `snake_case`. No banco, tabelas e colunas seguem `PascalCase`, conforme o modelo do desafio. Não existe rota para promover um leitor existente a escritor; essa alteração exige uma nova operação administrativa ou atualização controlada no banco.
=======
O cadastro público cria usuários com perfil `LEITOR`; a criação de escritores e a promoção de leitores ativos são restritas ao BackOffice. O BackOffice também pode publicar livros para um escritor ativo, informando `id_usuario` ou `IDUsuario` no corpo da requisição. Escritores publicam para si mesmos.

As requisições JSON aceitam campos em `snake_case` e `PascalCase`; as respostas continuam em `snake_case`. No banco, tabelas e colunas seguem `PascalCase`, conforme o modelo do desafio.
>>>>>>> fc07dd0 (fix(backend): update backend)

## Testes

Execute os comandos abaixo no diretório `backend/`. Se ainda não tiver um arquivo `.env`, crie-o a partir do exemplo:

```bash
cp .env.example .env
uv sync
docker compose up -d db
uv run --env-file .env python -m pytest -q
```

O PostgreSQL precisa estar disponível e `TEST_DATABASE_URL` deve apontar exatamente para `library_test`, como no `.env.example`. Em um volume Docker novo, o banco de teste é criado automaticamente. Se o volume já existia e o banco ainda não foi criado, execute uma vez:

```bash
docker compose exec db sh -c 'createdb -U "$POSTGRES_USER" library_test'
```

O `conftest` recusa SQLite e qualquer banco que não se chame `library_test`. A suíte apaga e recria as tabelas desse banco; nunca aponte `TEST_DATABASE_URL` para `library` ou para dados que queira preservar. Para rodar um teste específico, informe o caminho e o nome do teste:

```bash
uv run --env-file .env python -m pytest tests/test_users.py::test_app_lifespan_creates_tables_and_seeds_admin -q
```

## Decisões e limites atuais

- O backend é uma API REST; a documentação Swagger/ReDoc é a interface disponível para explorar seus recursos. A rota raiz `/` não tem uma página própria.
- PostgreSQL é o único banco suportado nesta configuração. No startup, os arquivos SQL de [`database/migrations`](./database/migrations/) criam o esquema em bancos vazios. Em bancos existentes, o histórico é inicializado sem reaplicar essas criações, e tabelas e colunas legadas são migradas uma vez para os nomes singulares em `PascalCase`, preservando os registros. Faça backup antes de atualizar um banco existente.
- O CORS aceita as origens explícitas configuradas em `AUTH_ALLOWED_ORIGINS`; credenciais são permitidas sem wildcard de origem. O valor local padrão é `http://localhost:4200`.
- O upload aceita JPEG, PNG e WEBP, verifica o conteúdo do arquivo (não confia apenas no nome ou no MIME enviado), rejeita imagens animadas e regrava a imagem para remover metadados. O cadastro e a edição também validam que os caminhos informados correspondem a arquivos existentes no armazenamento e a extensões suportadas. O limite é 10 MiB por arquivo, 30 MiB e 50 megapixels por requisição, além de 25 megapixels por imagem.
- Os arquivos são armazenados em `UPLOAD_DIR` (por padrão `backend/uploads/` quando iniciado a partir do diretório `backend/`). No Compose, ficam no volume Docker `book_images_data`, separado do banco relacional.
- A tabela `ImagemLivro` guarda apenas a referência (`Caminho`) e a ordem (`Ordem`); o binário fica no sistema de arquivos. Isso evita inserir arquivos grandes no banco e permite servir o conteúdo pela rota estática `/media`. Para uma implantação com várias instâncias ou armazenamento distribuído, um serviço de objetos como S3 seria mais apropriado do que disco local.
- Datas são geradas em UTC e armazenadas sem informação de fuso para manter compatibilidade com as colunas existentes.
- A configuração inicial é destinada ao desenvolvimento local. Em produção, configure credenciais e `SECRET_KEY` seguros e apropriados ao ambiente.
