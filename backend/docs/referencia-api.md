# Referência da API

Referência técnica dos endpoints, payloads, parâmetros, limites e configurações. Para aprender um fluxo, consulte o [tutorial](./tutoriais/primeira-publicacao.md); para tarefas, consulte os [guias práticos](./guias-praticos.md).

## Convenções

- Prefixo das rotas: `/api`.
- Documentação OpenAPI: `/openapi.json`; interfaces Swagger e ReDoc: `/docs` e `/redoc`.
- Rotas protegidas recebem `Authorization: Bearer <token>`.
- Campos e valores do domínio na API usam a convenção do projeto em português.

## Rotas

| Método | Rota | Acesso | Descrição |
| --- | --- | --- | --- |
| `POST` | `/api/auth/register` | Público | Cadastra um leitor. |
| `POST` | `/api/auth/login` | Público | Autentica e retorna `access_token` e `token_type`. |
| `POST` | `/api/backoffice/escritores` | BackOffice | Cadastra um escritor. |
| `GET` | `/api/books` | Público | Lista livros disponíveis. |
| `GET` | `/api/books/autocomplete` | Público | Sugere livros disponíveis por título ou autor. |
| `GET` | `/api/books/mine` | Escritor/BackOffice | Escritor vê as próprias obras; BackOffice vê todas. |
| `POST` | `/api/books/images` | Escritor/BackOffice | Upload de imagens, retorna `Caminho` e `Ordem`. |
| `POST` | `/api/books` | Escritor/BackOffice | Cria um livro. |
| `PATCH` | `/api/books/{book_id}` | Escritor/BackOffice | Atualiza os campos enviados. |
| `GET` | `/api/favorites` | Leitor | Lista os favoritos do leitor autenticado. |
| `PUT` | `/api/favorites/{book_id}` | Leitor | Adiciona o livro disponível aos favoritos. |
| `DELETE` | `/api/favorites/{book_id}` | Leitor | Remove o favorito. |

Não há rota de exclusão de livros; publicação e disponibilidade são gerenciadas por criação e edição.

## Autenticação

`POST /api/auth/register` recebe:

```json
{
  "nome": "Nome do leitor",
  "email": "leitor@example.com",
  "login": "leitor",
  "senha": "senha com pelo menos seis caracteres"
}
```

O endpoint público cria somente leitores. Login e e-mail são únicos. Os nomes `Nome`, `Email`, `Login` e `Senha` ainda são aceitos como aliases temporários, mas os novos consumidores devem usar `nome`, `email`, `login` e `senha`.

`POST /api/auth/login` recebe `login` e `senha`; a resposta inclui `access_token` e `token_type: "bearer"`. O token JWT usa HS256, contém a identificação do usuário e expira em oito horas. As rotas protegidas verificam o token e recarregam o usuário do banco, rejeitando contas inexistentes ou inativas.

A senha é processada com HMAC-SHA384 usando `PASSWORD_PEPPER`, codificada em Base64 e armazenada com bcrypt usando custo 12. `SECRET_KEY` assina os tokens JWT; ambas as variáveis são obrigatórias e devem ser privadas e estáveis em cada ambiente.

## Livros

### Criar

`POST /api/books` recebe `Nome` (1–200 caracteres), `Descricao` (não vazia), `Imagens` (mínimo três) e `Disponivel` (opcional, padrão `true`). Cada item de `Imagens` tem `Caminho` e `Ordem` (inteiro maior ou igual a 1). O BackOffice também envia `IDUsuario` do escritor ativo; o escritor autenticado publica para si mesmo.

Os caminhos de imagem precisam apontar para arquivos existentes no armazenamento do backend e usar extensão JPEG, PNG ou WebP. Use as referências retornadas por `POST /api/books/images`.

### Atualizar

`PATCH /api/books/{book_id}` aceita qualquer combinação de `Nome`, `Descricao`, `Disponivel` e `Imagens`. Campos omitidos não são alterados; se `Imagens` for enviada, a lista é substituída e deve conter ao menos três referências válidas. Escritores só podem editar os próprios livros.

### Resposta do livro

`BookResponse` contém `IDLivro`, `Nome`, `Descricao`, `Disponivel`, `Autor` (`IDUsuario`, `Nome`), `Imagens` (`IDImagemLivro`, `Caminho`, `Ordem`), `CriadoEm` e `AtualizadoEm`.

## Catálogo e autocomplete

`GET /api/books` aceita:

| Parâmetro | Tipo / limite | Padrão | Descrição |
| --- | --- | --- | --- |
| `nome` | string opcional | — | Busca parcial no nome do livro, sem diferenciar maiúsculas de minúsculas. |
| `autor` | string opcional | — | Busca parcial no nome do escritor, sem diferenciar maiúsculas de minúsculas. |
| `page` | inteiro >= 1 | `1` | Página. |
| `size` | inteiro de 1 a 100 | `20` | Tamanho da página. |

A resposta tem `items`, `total`, `page` e `size`. A listagem inclui somente livros disponíveis e é ordenada por nome e identificador.

`GET /api/books/autocomplete` requer `q` com pelo menos um caractere e aceita `limit` entre 1 e 20 (padrão `10`). A busca considera nome do livro ou do autor e retorna `IDLivro`, `Nome` e `Autor`.

## Upload e formatos de imagem

`POST /api/books/images` recebe de 3 a 10 arquivos multipart no campo `files`. Formatos aceitos: JPEG, PNG e WebP, detectados pelo conteúdo, não apenas pelo nome ou pelo MIME declarado. SVG, GIF, imagens animadas e arquivos inválidos são rejeitados.

| Limite | Valor |
| --- | --- |
| Tamanho por imagem | 10 MiB |
| Tamanho total por requisição | 30 MiB |
| Pixels por imagem | 25 milhões |
| Pixels totais por requisição | 50 milhões |
| Quantidade por requisição de upload | 3 a 10 |
| Quantidade mínima associada a um livro | 3 |

Os arquivos normalizados são gravados em `UPLOAD_DIR` e servidos por `/media/<arquivo>`. O banco guarda somente o caminho e a ordem.

## Favoritos

- Apenas `LEITOR` acessa as três rotas.
- `PUT /api/favorites/{book_id}` aceita livros disponíveis e retorna `204`; uma inclusão repetida também retorna `204`.
- `GET /api/favorites` retorna os livros associados ao usuário autenticado.
- `DELETE /api/favorites/{book_id}` retorna `204`; associação inexistente retorna `404`.

## Perfis e autorização

| Ação | Visitante | `LEITOR` | `ESCRITOR` | `BACKOFFICE` |
| --- | --- | --- | --- | --- |
| Consultar catálogo disponível | Sim | Sim | Sim | Sim |
| Gerenciar próprios favoritos | Não | Sim | Não | Não |
| Publicar livro | Não | Não | Sim, para si | Sim, para escritor ativo |
| Ver área de publicações | Não | Não | Próprias | Todas |
| Editar livro | Não | Não | Próprio | Qualquer |
| Cadastrar escritores | Não | Não | Não | Sim |

## Códigos HTTP usados

| Código | Uso |
| --- | --- |
| `201` | Leitor, escritor, livro ou imagens criados. |
| `204` | Favorito adicionado/removido. |
| `401` | Token ausente/inválido ou credenciais inválidas. |
| `403` | Perfil sem permissão ou escritor acessando publicação alheia. |
| `404` | Livro ou favorito inexistente. |
| `409` | Login ou e-mail duplicado. |
| `413` | Tamanho de imagem ou lote excedido. |
| `422` | Payload, parâmetro, formato ou regra de negócio inválidos. |

## Configuração

| Variável | Finalidade | Valor local de exemplo |
| --- | --- | --- |
| `DATABASE_URL` | URL SQLAlchemy. Obrigatória para iniciar a aplicação. | `sqlite:///./database/app.db` |
| `UPLOAD_DIR` | Diretório dos arquivos de imagem. | `./uploads` |
| `SECRET_KEY` | Chave de assinatura JWT. Use valor privado fora do desenvolvimento local. | `troque-esta-chave-em-producao` no `.env.example` |
| `PASSWORD_PEPPER` | Pepper secreto aplicado às senhas antes do bcrypt. | `sua_chave_aleatoria_aqui` no `.env.example` |
| `BACKOFFICE_LOGIN` | Login do seed. | `admin` |
| `BACKOFFICE_EMAIL` | E-mail do seed. | `admin@livros.local` |
| `BACKOFFICE_PASSWORD` | Senha do seed. | `Admin123!` |
| `TEST_DATABASE_URL` | Banco exclusivo para testes, se diferente do padrão temporário. | — |

O `.env.example` e o Docker Compose contêm valores de desenvolvimento. Não os use em produção. O SQLite local usa arquivo relativo ao diretório de execução; o Compose configura PostgreSQL e `UPLOAD_DIR=/app/uploads`.

## Modelo de dados

| Tabela / modelo | Campos principais e relações |
| --- | --- |
| `usuarios` / `User` | Identidade, e-mail, login, `SenhaHash`, `Perfil`, `Ativo`, criação. |
| `livros` / `Book` | Nome, descrição, disponibilidade, `IDUsuario` autor, datas. |
| `imagens_livro` / `BookImage` | `IDLivro`, `Caminho`, `Ordem`. |
| `favoritos` / `Favorite` | Associação e data; chave primária composta `IDUsuario`, `IDLivro`. |

O esquema é inicializado por `Base.metadata.create_all()`; não há migrações versionadas.
