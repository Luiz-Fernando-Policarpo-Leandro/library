# Implementação do backend

Este documento organiza a implementação por área do sistema e registra as decisões tomadas ao longo do desenvolvimento. Ele descreve o backend da Plataforma de Publicação de Livros conforme o [Teste de Desenvolvedor FullStack](../Teste_Desenvolvedor_FullStack.pdf). Para detalhes completos das regras e dos fluxos, consulte o [índice da documentação da API](./INDICE_DOCUMENTACAO_API.md).

## Índice

- [1. API e endpoints](#1-api-e-endpoints)
- [2. Lógica de negócio](#2-lógica-de-negócio)
- [3. Modelos e relacionamentos](#3-modelos-e-relacionamentos)
- [4. Banco de dados](#4-banco-de-dados)
- [5. Upload e armazenamento de imagens](#5-upload-e-armazenamento-de-imagens)
- [6. Autenticação e autorização](#6-autenticação-e-autorização)
- [7. Inicialização e seed](#7-inicialização-e-seed)
- [8. Testes e execução](#8-testes-e-execução)
- [9. Histórico de implementação](#9-histórico-de-implementação)
- [10. Limites e próximos passos](#10-limites-e-próximos-passos)

## 1. API e endpoints

A aplicação é uma API REST em FastAPI. As rotas HTTP ficam em [`app/routers/`](./app/routers/), os schemas Pydantic que validam entradas e saídas ficam em [`app/schemas/`](./app/schemas/), e a documentação OpenAPI é exposta pelo Swagger (`/docs`) e ReDoc (`/redoc`).

| Método | Endpoint | Acesso | Responsabilidade |
| --- | --- | --- | --- |
| `POST` | `/api/auth/register` | Público | Cadastra leitores. |
| `POST` | `/api/auth/login` | Público | Autentica o usuário e retorna um JWT. |
| `POST` | `/api/backoffice/escritores` | BackOffice | Cadastra escritores. |
| `GET` | `/api/books` | Público | Lista livros disponíveis, com filtros por `nome` e `autor` e paginação. |
| `GET` | `/api/books/autocomplete?q=...` | Público | Sugere livros disponíveis por título ou autor. |
| `GET` | `/api/books/mine` | Escritor/BackOffice | Lista obras do escritor autenticado ou todas as obras para BackOffice. |
| `POST` | `/api/books/images` | Escritor/BackOffice | Recebe imagens e retorna seus caminhos e posições. |
| `POST` | `/api/books` | Escritor/BackOffice | Cria uma publicação com pelo menos três imagens. |
| `PATCH` | `/api/books/{book_id}` | Escritor/BackOffice | Edita uma publicação respeitando o perfil e a autoria. |
| `GET` | `/api/favorites` | Leitor | Lista os favoritos do leitor autenticado. |
| `PUT` | `/api/favorites/{book_id}` | Leitor | Adiciona um livro disponível aos favoritos. |
| `DELETE` | `/api/favorites/{book_id}` | Leitor | Remove um favorito. |

As rotas detalhadas, parâmetros, respostas e códigos HTTP estão na [referência da API](./docs/referencia-api.md#rotas).

## 2. Lógica de negócio

As regras são aplicadas no backend, não apenas no frontend. Os perfis determinam quem pode executar cada operação:

| Perfil | Regras principais |
| --- | --- |
| Visitante | Consulta o catálogo disponível, filtros e autocomplete sem autenticação. |
| `LEITOR` | Pode se cadastrar publicamente e gerenciar a própria lista de favoritos. |
| `ESCRITOR` | É cadastrado pelo BackOffice; cria e edita somente suas próprias publicações, inclusive a disponibilidade. |
| `BACKOFFICE` | Cadastra escritores, consulta todas as publicações e cria ou edita livros para escritores ativos. |

Regras específicas:

- Cada livro pertence a um escritor. O escritor autenticado é associado automaticamente à publicação; o BackOffice informa o `id_usuario` do escritor.
- Nome, descrição e no mínimo três imagens são obrigatórios. As imagens também são verificadas quanto à existência e ao formato permitido antes de serem vinculadas ao livro.
- Livros indisponíveis não aparecem no catálogo público e não podem ser adicionados aos favoritos.
- Um escritor não pode editar livros de outro escritor; tentativas são respondidas com `403`.
- A inclusão repetida do mesmo favorito não cria uma associação duplicada.

## 3. Modelos e relacionamentos

Os modelos SQLAlchemy estão em [`app/models/`](./app/models/). As entidades representam:

| Entidade | Responsabilidade |
| --- | --- |
| `User` / `Usuario` | Dados da conta, perfil, estado ativo e hash da senha. |
| `Book` / `Livro` | Título, descrição, disponibilidade, escritor autor e datas. |
| `BookImage` / `ImagemLivro` | `caminho` e `ordem` de cada imagem associada a um livro. |
| `Favorite` / `Favorito` | Associação entre leitor e livro favorito. |

As classes Python usam nomes em inglês e os atributos ORM internos usam `snake_case`; tabelas e colunas SQL seguem `PascalCase` conforme os arquivos em `database/migrations/`. Requisições JSON aceitam `PascalCase` e `snake_case`, enquanto respostas usam `snake_case`. Favoritos usam chave composta por `IDUsuario` e `IDLivro`, impedindo associações duplicadas.

## 4. Banco de dados

A conexão, sessão e configuração do SQLAlchemy ficam em [`app/database/base.py`](./app/database/base.py).

- **PostgreSQL:** único banco suportado; `library` é usado pela aplicação.
- **Testes:** executam exclusivamente em `library_test`. O `conftest` recusa URLs que não sejam PostgreSQL ou que apontem para outro nome de banco.
- **Inicialização do esquema:** bancos vazios são criados pelos arquivos SQL versionados; bancos existentes passam pela migração de compatibilidade e pelo `Base.metadata.create_all()` uma única vez.
- **Migrações:** `schema_migrations` registra os arquivos SQL aplicados. `schema.py` é usado somente para migrar bancos anteriores ao esquema atual; novas mudanças devem ser adicionadas como novos arquivos SQL numerados.
- **Imagens:** o banco guarda somente `caminho` e `ordem`; os bytes ficam no sistema de arquivos (detalhado na próxima seção).

## 5. Upload e armazenamento de imagens

O fluxo é dividido entre receber o arquivo e associar sua referência ao livro:

1. Um escritor ou usuário BackOffice envia de 3 a 10 arquivos multipart no campo `files` para `POST /api/books/images`.
2. O backend valida o conteúdo real com Pillow, aceita **JPEG, PNG e WebP**, rejeita formatos não permitidos e imagens inválidas/animadas, normaliza os arquivos e gera nomes aleatórios.
3. Os arquivos são gravados no diretório `UPLOAD_DIR`; a API devolve referências como `/media/<arquivo>` e a ordem de cada imagem.
4. O cliente envia essas referências no campo `imagens` ao criar ou atualizar o livro.
5. Antes de salvar a publicação, a API verifica que cada caminho está dentro do armazenamento, existe como arquivo e usa uma extensão permitida. Referências ausentes ou externas são rejeitadas com `422`.
6. Os arquivos são servidos publicamente em `/media`; isso permite que o catálogo carregue as imagens sem autenticação.

**Onde os arquivos ficam:**

| Ambiente | Localização |
| --- | --- |
| Execução local a partir de `backend/` | `backend/uploads/` por padrão (`UPLOAD_DIR=./uploads`). |
| Docker Compose | `/app/uploads`, persistido no volume `book_images_data`. |
| URL servida pela API | `http://127.0.0.1:8000/media/<arquivo>` em desenvolvimento local. |

Cada imagem pode ter até 10 MiB; o lote tem limite de 30 MiB, 25 megapixels por imagem e 50 megapixels no total. O caminho e a ordem são persistidos na tabela `ImagemLivro`; o conteúdo binário não é armazenado no banco. Arquivos órfãos ou substituídos não são removidos automaticamente nesta etapa.

O serviço de armazenamento e validação está em [`app/services/image_storage.py`](./app/services/image_storage.py); a rota de upload e as operações de criação/edição ficam em [`app/routers/book_router.py`](./app/routers/book_router.py).

## 6. Autenticação e autorização

A autenticação e as funções de segurança estão em [`app/core/security.py`](./app/core/security.py):

- As senhas são preparadas com HMAC-SHA384 usando `PASSWORD_PEPPER`, codificadas em Base64 e armazenadas com bcrypt e custo 12.
- O login retorna um JWT assinado com HS256, válido por oito horas.
- Em cada chamada protegida, o backend valida o token e carrega o usuário atual do banco; usuários inativos ou inexistentes não são autorizados.
- As rotas verificam o perfil e, para escritores, a autoria da publicação.
- `SECRET_KEY` assina os JWTs e `PASSWORD_PEPPER` protege o processamento das senhas; ambas são obrigatórias e devem ser substituídas em produção.

## 7. Inicialização e seed

O `lifespan` do FastAPI, em [`app/main.py`](./app/main.py), cria as tabelas, prepara o diretório de imagens e executa o seed inicial.

O seed em [`app/database/seed.py`](./app/database/seed.py) cria o usuário BackOffice quando o login configurado ainda não existe. Login, e-mail e senha podem ser configurados por `BACKOFFICE_LOGIN`, `BACKOFFICE_EMAIL` e `BACKOFFICE_PASSWORD`. Se o login já pertencer a uma conta de outro perfil, a inicialização falha explicitamente em vez de alterar a conta.

## 8. Testes e execução

Os testes ficam em [`tests/`](./tests/) e cobrem cadastro e login, seed, banco, catálogo, validação e armazenamento de imagens, permissões e favoritos. Há casos para os formatos JPEG, PNG e WebP, além de imagens inválidas e caminhos inexistentes.

Para executar localmente, a partir de `backend/`:

```bash
uv sync
cp .env.example .env
uv run --env-file .env uvicorn app.main:app --reload
```

Para executar os testes:

```bash
uv run pytest
```

Para iniciar a API e o PostgreSQL pelo Docker Compose:

```bash
docker compose up --build
```

As variáveis de ambiente e os exemplos de chamadas estão no [README do backend](./README.md).

## 9. Histórico de implementação

1. **Requisitos e modelagem:** funcionalidades organizadas em usuários/perfis, livros, imagens e favoritos.
2. **Persistência:** conexão SQLAlchemy exclusiva para PostgreSQL, com bancos separados para a aplicação (`library`) e testes (`library_test`).
3. **Autenticação e administração:** cadastro de leitores, JWT, hash bcrypt, autorização por perfil, criação de escritores pelo BackOffice e seed idempotente.
4. **Livros e catálogo:** cadastro e edição, controle de autoria/disponibilidade, filtros, paginação, autocomplete e listagem de obras próprias.
5. **Favoritos:** inclusão, listagem e remoção com chave composta para evitar duplicidades.
6. **Revisão técnica:** inicialização com `lifespan`, consultas com `select()` e criação de usuários centralizada em serviço.
7. **Upload de imagens:** validação e normalização com Pillow, persistência em disco, exposição pela rota `/media` e validação das referências associadas ao livro.
8. **Testes e documentação:** testes dos principais fluxos e documentação organizada por área funcional e técnica.

## 10. Limites e próximos passos

- A integração do frontend com o upload permanece separada; a API já fornece os caminhos necessários para essa integração.
- A migração Python em `schema.py` cobre a transição de esquemas antigos; mudanças futuras devem ser adicionadas como arquivos SQL incrementais em `database/migrations/`.
- O armazenamento local é adequado para desenvolvimento e uma instância. Múltiplas instâncias precisam compartilhar os arquivos ou migrar para armazenamento de objetos.
- A API publica OpenAPI/Swagger e ReDoc; não gera um documento PDF formal do projeto.
