# Implementação do backend

Este documento organiza a implementação por área do sistema e registra as decisões tomadas ao longo do desenvolvimento. Ele descreve o backend da Plataforma de Publicação de Livros conforme o [Teste de Desenvolvedor FullStack](../Teste_Desenvolvedor_FullStack.md). Para detalhes completos das regras e dos fluxos, consulte o [índice da documentação da API](./INDICE_DOCUMENTACAO_API.md).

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
| `POST` | `/api/auth/login` | Público | Autentica o usuário e configura o cookie HttpOnly da sessão; o JWT não é exposto no corpo. |
| `PATCH` | `/api/auth/password` | Autenticado | Troca a própria senha e encerra as demais sessões. |
| `PATCH` | `/api/backoffice/usuarios/{user_id}/senha` | BackOffice | Redefine a senha de uma conta. |
| `POST` | `/api/backoffice/escritores` | BackOffice | Cadastra escritores. |
| `GET` | `/api/backoffice/usuarios` | BackOffice | Lista usuários para administração. |
| `POST` | `/api/backoffice/usuarios/{user_id}/promover` | BackOffice | Promove um leitor ativo a escritor. |
| `POST` | `/api/backoffice/usuarios/{user_id}/despromover` | BackOffice | Reverte um escritor ativo para leitor. |
| `PATCH` | `/api/backoffice/usuarios/{user_id}/situacao` | BackOffice | Ativa ou desativa uma conta sem permitir auto-desativação. |
| `GET` | `/api/books` | Público | Lista livros disponíveis, com filtros por `nome` e `autor` e paginação. |
| `GET` | `/api/books/autocomplete?q=...` | Público | Sugere livros disponíveis por título ou autor. |
| `GET` | `/api/books/mine` | Escritor/BackOffice | Lista obras do escritor autenticado ou todas as obras para BackOffice. |
| `POST` | `/api/books/images` | Escritor/BackOffice | Recebe imagens e retorna seus caminhos e posições. |
| `POST` | `/api/books` | Escritor/BackOffice | Cria uma publicação com pelo menos três imagens. |
| `PATCH` | `/api/books/{book_id}` | Escritor/BackOffice | Edita uma publicação respeitando o perfil e a autoria. |
| `GET` | `/api/favorites` | Leitor/Escritor | Lista somente os favoritos do usuário autenticado. |
| `PUT` | `/api/favorites/{book_id}` | Leitor/Escritor | Adiciona um livro disponível aos favoritos. |
| `DELETE` | `/api/favorites/{book_id}` | Leitor/Escritor | Remove um favorito do usuário autenticado. |

As rotas detalhadas, parâmetros, respostas e códigos HTTP estão na [referência da API](./docs/referencia-api.md#rotas).

## 2. Lógica de negócio

As regras são aplicadas no backend, não apenas no frontend. Os perfis determinam quem pode executar cada operação:

| Perfil | Regras principais |
| --- | --- |
| Visitante | Consulta o catálogo disponível, filtros e autocomplete sem autenticação. |
| `LEITOR` | Pode se cadastrar publicamente e gerenciar a própria lista de favoritos. |
| `ESCRITOR` | É cadastrado pelo BackOffice; cria e edita somente suas próprias publicações, inclusive a disponibilidade, e pode gerenciar os próprios favoritos. |
| `BACKOFFICE` | Cadastra escritores, consulta todas as publicações, administra contas e cria ou edita livros para escritores ativos. |

Regras específicas:

- Cada livro pertence a um escritor. O escritor autenticado é associado automaticamente à publicação; o BackOffice informa o `id_usuario` do escritor.
- Nome, descrição e no mínimo três imagens são obrigatórios. As imagens também são verificadas quanto à existência e ao formato permitido antes de serem vinculadas ao livro.
- Livros indisponíveis não aparecem no catálogo público e não podem ser adicionados aos favoritos.
- Um escritor não pode editar livros de outro escritor; tentativas são respondidas com `403`.
- A inclusão repetida do mesmo favorito não cria uma associação duplicada.
- Perfis ativos não expõem e-mail, login nem situação da conta a visitantes ou outros usuários; esses dados ficam restritos ao próprio usuário e ao BackOffice. Perfis inativos e perfis BackOffice só podem ser consultados pelo BackOffice, inclusive por ID.
- Tentativas de login erradas são bloqueadas por conta e por IP, com resposta `429` e `Retry-After`.

## 3. Modelos e relacionamentos

Os modelos SQLAlchemy estão em [`app/models/`](./app/models/). As entidades representam:

| Entidade | Responsabilidade |
| --- | --- |
| `User` / `Usuario` | Dados da conta, perfil, estado ativo, hash da senha e versão da credencial (usada para revogar sessões). |
| `Book` / `Livro` | Título, descrição, disponibilidade, escritor autor e datas. |
| `BookImage` / `ImagemLivro` | `caminho` e `ordem` de cada imagem associada a um livro. |
| `Favorite` / `Favorito` | Associação entre leitor ou escritor e livro favorito. |

As classes Python usam nomes em inglês e os atributos ORM internos usam `snake_case`; tabelas e colunas SQL seguem `PascalCase` conforme os arquivos em `database/migrations/`. Requisições JSON aceitam `PascalCase` e `snake_case`, enquanto respostas usam `snake_case`. Favoritos usam chave composta por `IDUsuario` e `IDLivro`, impedindo associações duplicadas. A permissão de escritores favoritar é uma extensão em relação ao enunciado; o BackOffice não pode favoritar.

## 4. Banco de dados

A conexão, sessão e configuração do SQLAlchemy ficam em [`app/database/base.py`](./app/database/base.py).

- **SQLite:** banco padrão local; o esquema é criado pelos modelos SQLAlchemy no startup e o arquivo padrão fica em `database/library.sqlite3`.
- **PostgreSQL:** opção no Docker Compose; `library` é usado pela API e os arquivos SQL versionados em `database/migrations/` criam o esquema. `schema_migrations` registra as versões; `schema.py` migra esquemas PostgreSQL legados.
- **Testes:** usam SQLite em memória por padrão. Também aceitam PostgreSQL exclusivamente em `library_test`; o `conftest` recusa outros bancos para proteger dados de desenvolvimento.
- O arquivo legado `database/app.db` não é migrado automaticamente.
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

O formulário Angular de livro envia imagens ao endpoint de upload e associa os caminhos retornados à publicação.

## 6. Autenticação e autorização

A autenticação e as funções de segurança estão em [`app/core/security.py`](./app/core/security.py):

- As senhas são preparadas com HMAC-SHA384 usando `PASSWORD_PEPPER`, codificadas em Base64 e armazenadas com bcrypt e custo 12.
- A política de senha ([`app/core/password_policy.py`](./app/core/password_policy.py)) exige no mínimo oito caracteres, uma letra, um número e rejeita senhas comuns.
- O login define um cookie HttpOnly com JWT assinado por HS256, válido por oito horas, com `iss`, `aud`, `iat`, `jti` e a versão da credencial; o token não é retornado no corpo nem armazenado pelo frontend.
- Em cada chamada protegida, o backend valida o token e carrega o usuário atual do banco; usuários inativos ou inexistentes não são autorizados, e tokens de versões antigas de credencial são recusados.
- As rotas verificam o perfil e, para escritores, a autoria da publicação.
- `SECRET_KEY` assina os JWTs e `PASSWORD_PEPPER` protege o processamento das senhas; ambas são obrigatórias e devem ser substituídas em produção.

Proteções adicionais:

- **Força bruta:** [`app/core/rate_limit.py`](./app/core/rate_limit.py) bloqueia login e cadastro por contagem de tentativas em janela deslizante (por conta e por IP), respondendo `429` com `Retry-After`.
- **Enumeração de usuários:** o login executa a mesma quantidade de verificações bcrypt para contas existentes e inexistentes, evitando diferença de tempo na resposta.
- **CSRF:** operações que alteram dados autenticadas por cookie exigem `Origin` na lista de `AUTH_ALLOWED_ORIGINS`.
- **Revogação:** trocar a senha, redefinir a senha ou desativar uma conta incrementa `CredencialVersao` e invalida os tokens anteriores.
- **Cabeçalhos de segurança:** [`app/core/security_headers.py`](./app/core/security_headers.py) adiciona `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, `Content-Security-Policy` e HSTS quando o cookie é seguro.
- **Configuração de produção:** com `ENVIRONMENT=production` a aplicação se recusa a iniciar com chaves curtas, cookie sem `Secure`, origens em `http://` ou senha do BackOffice ausente/fraca.

## 7. Inicialização e seed

O `lifespan` do FastAPI, em [`app/main.py`](./app/main.py), cria as tabelas, prepara o diretório de imagens e executa o seed inicial.

Em SQLite, [`app/database/sqlite_migrations.py`](./app/database/sqlite_migrations.py) migra bancos antigos (tabelas `usuarios`, `livros`, ...) para os nomes atuais em `PascalCase` preservando os registros e adiciona colunas novas. Em PostgreSQL, os arquivos SQL versionados em [`database/migrations/`](./database/migrations/) fazem o mesmo papel.

O seed em [`app/database/seed.py`](./app/database/seed.py) cria o usuário BackOffice quando o login configurado ainda não existe. Login, e-mail e senha podem ser configurados por `BACKOFFICE_LOGIN`, `BACKOFFICE_EMAIL` e `BACKOFFICE_PASSWORD`. Se o login já pertencer a uma conta de outro perfil, a inicialização falha explicitamente em vez de alterar a conta. Em produção, `BACKOFFICE_PASSWORD` é obrigatória e precisa cumprir a política de senha.

Para trocar a senha do administrador em um banco existente, use [`scripts/reset_admin_password.py`](./scripts/reset_admin_password.py).

## 8. Testes e execução

Os testes ficam em [`tests/`](./tests/) e cobrem cadastro e login, seed, banco, catálogo, validação e armazenamento de imagens, permissões e favoritos. Há casos para os formatos JPEG, PNG e WebP, além de imagens inválidas e caminhos inexistentes. [`tests/test_security.py`](./tests/test_security.py) cobre limite de tentativas, tempo constante de resposta do login, exposição de dados privados, troca e redefinição de senha, revogação de sessões, cabeçalhos de segurança e rejeição de tokens forjados.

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
docker compose --env-file backend/.env up --build
```

Execute o comando na raiz do repositório. As variáveis de ambiente e os exemplos de chamadas estão no [README do backend](./README.md).

## 9. Histórico de implementação

1. **Requisitos e modelagem:** funcionalidades organizadas em usuários/perfis, livros, imagens e favoritos.
2. **Persistência:** SQLite local e PostgreSQL opcional no Docker Compose; os testes usam SQLite em memória ou o banco PostgreSQL dedicado `library_test`.
3. **Autenticação e administração:** cadastro de leitores, JWT, hash bcrypt, autorização por perfil, criação de escritores pelo BackOffice e seed idempotente.
4. **Livros e catálogo:** cadastro e edição, controle de autoria/disponibilidade, filtros, paginação, autocomplete e listagem de obras próprias.
5. **Favoritos:** inclusão, listagem e remoção com chave composta para evitar duplicidades.
6. **Revisão técnica:** inicialização com `lifespan`, consultas com `select()` e criação de usuários centralizada em serviço.
7. **Upload de imagens:** validação e normalização com Pillow, persistência em disco, exposição pela rota `/media` e validação das referências associadas ao livro.
8. **Testes e documentação:** testes dos principais fluxos e documentação organizada por área funcional e técnica.
9. **Hardening de segurança:** limite de tentativas de login/cadastro, resposta de login com tempo constante, política de senha, revogação de sessões por versão de credencial, troca e redefinição de senha, ocultação de dados privados no perfil público, cabeçalhos de segurança, validação obrigatória de configuração em produção, migração de hashes antigos e migração de esquema SQLite legado.

## 10. Limites e próximos passos

- A migração Python em `schema.py` cobre a transição de esquemas antigos; mudanças futuras devem ser adicionadas como arquivos SQL incrementais em `database/migrations/`. O SQLite usa `sqlite_migrations.py` porque não executa a sintaxe PostgreSQL dos arquivos SQL.
- O armazenamento local é adequado para desenvolvimento e uma instância. Múltiplas instâncias precisam compartilhar os arquivos ou migrar para armazenamento de objetos.
- O limitador de tentativas vive na memória do processo; com várias réplicas, use Redis para aplicar o limite globalmente.
- Não há refresh token: um token copiado continua válido até a expiração (8 horas) ou até que a credencial seja trocada.
- A API publica OpenAPI/Swagger e ReDoc em desenvolvimento; em produção (`ENVIRONMENT=production`) essas rotas ficam desabilitadas. Não gera um documento PDF formal do projeto.
