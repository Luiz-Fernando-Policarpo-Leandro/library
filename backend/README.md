# Backend — Plataforma de Publicação de Livros

API responsável pelas regras de negócio da Plataforma de Publicação de Livros. Ela permite que visitantes consultem o catálogo, leitores gerenciem favoritos e escritores e usuários do BackOffice administrem publicações. A aplicação cliente (frontend) é separada deste backend.

## Documentação da API

A documentação detalhada segue o modelo Diátaxis: [tutorial](./docs/tutoriais/primeira-publicacao.md), [guias práticos](./docs/guias-praticos.md), [referência](./docs/referencia-api.md) e [explicações](./docs/arquitetura-e-conceitos.md). Decisões arquiteturais estão registradas como [ADRs](./docs/adr/README.md).

## Tecnologias

- **Python 3.14 ou superior**
- **FastAPI** para criação da API REST e geração da documentação OpenAPI
- **SQLAlchemy** para persistência e consultas ao banco
- **Pillow** para validar, normalizar e salvar imagens enviadas
- **SQLite** como banco padrão e **PostgreSQL** no Docker Compose
- **JWT** para autenticação, **bcrypt** para hash de senhas e **pepper** via HMAC-SHA384
- **pytest** e **httpx** para testes

## O que está implementado

- Cadastro público de leitores e autenticação por login e senha.
- Perfis `LEITOR`, `ESCRITOR` e `BACKOFFICE`, com autorização aplicada nos endpoints.
- Criação do usuário inicial do BackOffice quando a aplicação inicia.
- Cadastro de escritores pelo BackOffice.
- Cadastro e edição de livros, com controle de disponibilidade e associação ao escritor autor.
- Upload de 3 a 10 imagens por requisição, validação do conteúdo real e armazenamento em disco; os livros persistem a URL e a ordem de cada imagem.
- Catálogo público de livros disponíveis, com filtros por nome e autor, paginação e autocomplete.
- Listagem das publicações do escritor autenticado, incluindo livros indisponíveis.
- Inclusão, remoção e consulta de favoritos para leitores autenticados.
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
├── database/       # arquivo SQLite padrão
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

Na inicialização, as tabelas são criadas automaticamente e o BackOffice inicial é incluído se o login configurado ainda não existir. A execução local usa o banco SQLite `backend/database/app.db` (caminho relativo ao diretório de execução, `backend/`). Para usar outro banco local, defina `DATABASE_URL`.

### Executar com Docker Compose e PostgreSQL

```bash
docker compose up --build
```

O Compose inicia o PostgreSQL e a API; a API fica disponível em `http://127.0.0.1:8000`. O volume `book_images_data` mantém os arquivos enviados quando os containers são recriados. Para parar os serviços sem apagar os dados, execute `docker compose down`. Evite `docker compose down -v` se quiser preservar o banco e as imagens.

### Variáveis de ambiente

O arquivo `.env.example` contém valores de desenvolvimento. Copie-o para `.env` e ajuste os valores conforme necessário:

| Variável              | Uso                                    | Valor padrão                    |
| --------------------- | -------------------------------------- | ------------------------------- |
| `DATABASE_URL`        | URL de conexão local                   | `sqlite:///./database/app.db`   |
| `UPLOAD_DIR`          | Diretório para os arquivos de imagem    | `./uploads`                     |
| `SECRET_KEY`          | Chave de assinatura dos tokens JWT     | `troque-esta-chave-em-producao` |
| `PASSWORD_PEPPER`     | Pepper secreto usado antes do bcrypt   | `sua_chave_aleatoria_aqui`      |
| `BACKOFFICE_LOGIN`    | Login do usuário inicial do BackOffice | `admin`                         |
| `BACKOFFICE_EMAIL`    | E-mail do usuário inicial              | `admin@livros.local`            |
| `BACKOFFICE_PASSWORD` | Senha do usuário inicial               | `Admin123!`                     |

O código de seed usa os valores padrão indicados se as variáveis do BackOffice não forem definidas. `DATABASE_URL`, `SECRET_KEY` e `PASSWORD_PEPPER` são obrigatórias para iniciar a aplicação. O Docker Compose configura a URL do PostgreSQL automaticamente; localmente, use os valores SQLite e de desenvolvimento do exemplo. Altere todas essas credenciais e configure uma chave secreta própria fora de ambientes locais; não use os valores de exemplo em produção.

Credenciais locais padrão:

```text
login: admin
senha: Admin123!
```

## Endpoints disponíveis

As rotas da API começam com `/api`. Endpoints protegidos exigem o cabeçalho `Authorization: Bearer <token>`, obtido pelo login.

| Método   | Endpoint                          | Acesso              | Descrição                                                         |
| -------- | --------------------------------- | ------------------- | ----------------------------------------------------------------- |
| `POST`   | `/api/auth/register`              | Público             | Cadastra um leitor                                                |
| `POST`   | `/api/auth/login`                 | Público             | Autentica e retorna um token JWT                                  |
| `GET`    | `/api/books`                      | Público             | Lista livros disponíveis; aceita `nome`, `autor`, `page` e `size` |
| `GET`    | `/api/books/autocomplete?q=termo` | Público             | Sugere livros disponíveis por nome ou autor                       |
| `GET`    | `/api/books/mine`                 | Escritor/BackOffice | Lista publicações próprias; o BackOffice pode consultar todas     |
| `POST`   | `/api/books/images`               | Escritor/BackOffice | Envia de 3 a 10 arquivos de imagem e retorna `Caminho` e `Ordem`  |
| `POST`   | `/api/books`                      | Escritor/BackOffice | Publica um livro com no mínimo três imagens                       |
| `PATCH`  | `/api/books/{book_id}`            | Escritor/BackOffice | Edita um livro; escritores só podem editar os próprios            |
| `POST`   | `/api/backoffice/escritores`      | BackOffice          | Cadastra um escritor                                              |
| `GET`    | `/api/favorites`                  | Leitor              | Lista os livros favoritos do leitor autenticado                   |
| `PUT`    | `/api/favorites/{book_id}`        | Leitor              | Adiciona um livro disponível aos favoritos                        |
| `DELETE` | `/api/favorites/{book_id}`        | Leitor              | Remove um livro dos favoritos                                     |

O cadastro público cria usuários com perfil `LEITOR`; a criação de escritores é restrita ao BackOffice. O BackOffice também pode publicar livros para um escritor ativo, informando `IDUsuario` no corpo da requisição. Escritores publicam para si mesmos.

Os campos de cadastro padronizados são `nome`, `email`, `login` e `senha`. Por compatibilidade temporária, a API também aceita `Nome`, `Email`, `Login` e `Senha`. Não existe rota para promover um leitor existente a escritor; essa alteração exige uma nova operação administrativa ou atualização controlada no banco.

## Exemplos de uso

Autentique-se para obter um token:

```bash
curl -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"login":"admin","senha":"Admin123!"}'
```

Use o `access_token` retornado para chamar uma rota protegida:

```bash
curl http://127.0.0.1:8000/api/books/mine \
  -H "Authorization: Bearer <access_token>"
```

Consulte o catálogo público sem autenticação:

```bash
curl "http://127.0.0.1:8000/api/books?nome=aventura&page=1&size=20"
```

O autocomplete aceita uma consulta não vazia e um limite entre 1 e 20 resultados:

```bash
curl "http://127.0.0.1:8000/api/books/autocomplete?q=aventura&limit=10"
```

Envie pelo menos três arquivos ao endpoint de upload usando o campo multipart `files`:

```bash
curl -X POST http://127.0.0.1:8000/api/books/images \
  -H "Authorization: Bearer <access_token>" \
  -F "files=@./capa-1.png" \
  -F "files=@./capa-2.jpg" \
  -F "files=@./capa-3.webp"
```

A resposta contém itens `Caminho` e `Ordem`. Envie essa lista no campo `Imagens` ao criar ou atualizar um livro. As imagens ficam disponíveis publicamente em `http://127.0.0.1:8000/media/<arquivo-gerado>`. Como `Caminho` começa com `/media/`, o frontend deve combiná-lo com a origem/base URL da API ao montar o endereço usado no elemento de imagem.

Ao criar ou atualizar um livro, a API valida que cada caminho aponta para um arquivo existente no armazenamento e usa uma extensão suportada (JPEG, PNG ou WEBP). Caminhos externos, arquivos inexistentes e extensões não permitidas são rejeitados com `422`; por isso, use os caminhos retornados pelo endpoint de upload.

## Testes

Execute os testes automatizados no diretório `backend/`:

```bash
SECRET_KEY=sua-chave-de-teste PASSWORD_PEPPER=seu-pepper-de-teste uv run python -m pytest -q
```

Por padrão, os testes usam um banco SQLite temporário e não alteram o banco de desenvolvimento. Para rodar a suíte em outro banco, defina `TEST_DATABASE_URL`, por exemplo:

```bash
TEST_DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/library_test uv run pytest
```

O banco informado em `TEST_DATABASE_URL` é apagado e recriado durante os testes; use somente uma base dedicada a testes.

## Decisões e limites atuais

- O backend é uma API REST; a documentação Swagger/ReDoc é a interface disponível para explorar seus recursos. A rota raiz `/` não tem uma página própria.
- O SQLite padrão e as tabelas são inicializados pela aplicação. A estrutura é criada com `Base.metadata.create_all` ao iniciar; não é necessário executar uma migração para o banco padrão.
- O CORS está configurado para permitir a origem local `http://localhost:4200`.
- O upload aceita JPEG, PNG e WEBP, verifica o conteúdo do arquivo (não confia apenas no nome ou no MIME enviado), rejeita imagens animadas e regrava a imagem para remover metadados. O cadastro e a edição também validam que os caminhos informados correspondem a arquivos existentes no armazenamento e a extensões suportadas. O limite é 10 MiB por arquivo, 30 MiB e 50 megapixels por requisição, além de 25 megapixels por imagem.
- Os arquivos são armazenados em `UPLOAD_DIR` (por padrão `backend/uploads/` quando iniciado a partir do diretório `backend/`). No Compose, ficam no volume Docker `book_images_data`, separado do banco relacional.
- A tabela `imagens_livro` continua guardando apenas a referência (`Caminho`) e a ordem; o binário fica no sistema de arquivos. Isso evita inserir arquivos grandes no banco e permite servir o conteúdo pela rota estática `/media`. Para uma implantação com várias instâncias ou armazenamento distribuído, um serviço de objetos como S3 seria mais apropriado do que disco local.
- Datas são geradas em UTC e armazenadas sem informação de fuso para manter compatibilidade com as colunas existentes.
- A configuração inicial é destinada ao desenvolvimento local. Em produção, configure credenciais e `SECRET_KEY` seguros e apropriados ao ambiente.
