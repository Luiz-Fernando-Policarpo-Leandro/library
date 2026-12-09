# Referência da API

Referência técnica dos endpoints, payloads, parâmetros, limites e configurações. Para aprender um fluxo, consulte o [tutorial](./tutoriais/primeira-publicacao.md); para tarefas, consulte os [guias práticos](./guias-praticos.md).

## Convenções

- Prefixo das rotas: `/api`.
- Documentação OpenAPI: `/openapi.json`; interfaces Swagger e ReDoc: `/docs` e `/redoc`.
- Rotas protegidas usam o cookie HttpOnly `access_token`; clientes compatíveis também podem enviar `Authorization: Bearer <token>`.
- Requisições JSON aceitam `snake_case` e `PascalCase`; respostas usam `snake_case`.
- Tabelas e colunas do banco usam os nomes singulares em `PascalCase` definidos nos arquivos SQL de `database/migrations/`.

## Rotas

| Método | Rota | Acesso | Descrição |
| --- | --- | --- | --- |
| `POST` | `/api/auth/register` | Público | Cadastra um leitor. |
| `POST` | `/api/auth/login` | Público | Autentica e configura o cookie HttpOnly da sessão. |
| `GET` | `/api/auth/me` | Autenticado | Recupera os dados do usuário associado à sessão. |
| `POST` | `/api/auth/logout` | Público | Remove o cookie da sessão. |
| `PATCH` | `/api/auth/password` | Autenticado | Troca a própria senha e encerra as demais sessões. |
| `POST` | `/api/backoffice/escritores` | BackOffice | Cadastra um escritor. |
| `GET` | `/api/backoffice/usuarios` | BackOffice | Lista usuários; aceita filtro opcional `perfil`. |
| `POST` | `/api/backoffice/usuarios/{user_id}/promover` | BackOffice | Promove um leitor ativo a escritor. |
| `POST` | `/api/backoffice/usuarios/{user_id}/despromover` | BackOffice | Reverte um escritor ativo para leitor. |
| `PATCH` | `/api/backoffice/usuarios/{user_id}/situacao` | BackOffice | Ativa ou desativa uma conta sem permitir auto-desativação. |
| `PATCH` | `/api/backoffice/usuarios/{user_id}/senha` | BackOffice | Redefine a senha de uma conta e encerra as sessões dela. |
| `GET` | `/api/users/{user_id}` | Público/Proprietário/BackOffice | Consulta perfis públicos; perfis BackOffice só podem ser consultados por usuários BackOffice. |
| `GET` | `/api/users/{user_id}/books` | Público/Proprietário/BackOffice | Lista livros; perfis BackOffice só podem ser consultados por usuários BackOffice. |
| `GET` | `/api/books` | Público/Autenticado | Lista livros disponíveis e informa `favorito` para o usuário autenticado. |
| `GET` | `/api/books/autocomplete` | Público | Sugere livros disponíveis por título ou autor. |
| `GET` | `/api/books/{book_id}` | Público/Proprietário/BackOffice | Obtém os detalhes; livros indisponíveis só são visíveis pelo escritor proprietário ou BackOffice. |
| `GET` | `/api/books/mine` | Escritor/BackOffice | Escritor vê as próprias obras; BackOffice vê todas. |
| `POST` | `/api/books/images` | Escritor/BackOffice | Envia de 1 a 10 imagens e retorna `caminho` e `ordem`. |
| `POST` | `/api/books` | Escritor/BackOffice | Cria um livro. |
| `PATCH` | `/api/books/{book_id}` | Escritor/BackOffice | Atualiza os campos enviados. |
| `GET` | `/api/favorites` | Leitor/Escritor | Lista somente os favoritos do usuário autenticado. |
| `PUT` | `/api/favorites/{book_id}` | Leitor/Escritor | Adiciona o livro disponível aos favoritos. |
| `DELETE` | `/api/favorites/{book_id}` | Leitor/Escritor | Remove o favorito do usuário autenticado. |

Não há rota de exclusão de livros; publicação e disponibilidade são gerenciadas por criação e edição.

Perfis ativos são consultáveis publicamente. Respostas a visitantes e outros usuários não incluem `email`, `login` nem `ativo`; esses campos são retornados somente ao próprio usuário autenticado ou ao BackOffice. Perfis inativos só são expostos ao BackOffice. A API de livros do perfil segue a mesma regra para livros indisponíveis. A edição continua autorizada apenas ao escritor proprietário ou ao BackOffice.

Tentativas de login erradas são contabilizadas por conta e por IP. Ao exceeded o limite, a API responde `429` com o cabeçalho `Retry-After`; um login bem-sucedido zera o contador da conta. O cadastro público também é limitado por IP.

## Autenticação

`POST /api/auth/register` recebe:

```json
{
  "nome": "Nome do leitor",
  "email": "leitor@example.com",
  "login": "leitor",
  "senha": "senha com pelo menos oito caracteres, uma letra e um número"
}
```

O endpoint público cria somente leitores. Login e e-mail são únicos. Os exemplos usam `snake_case`, mas as variantes `PascalCase` também são aceitas.

`POST /api/auth/login` recebe `login` e `senha`; a resposta contém `id_usuario`, `nome`, `email`, `login`, `perfil` (`LEITOR`, `ESCRITOR` ou `BACKOFFICE`) e `ativo`. O JWT não aparece no corpo: é definido no cookie `access_token` com `HttpOnly`, caminho `/api`, validade de oito horas e atributos `Secure`/`SameSite` configurados pelo ambiente.

`GET /api/auth/me` retorna os mesmos dados seguros do usuário autenticado. `/api/auth/logout` remove o cookie com os mesmos atributos e caminho. A sessão Angular é restaurada consultando `/me` ao iniciar a aplicação. O browser envia cookies via `withCredentials`; nenhum JWT é guardado em `localStorage` ou `sessionStorage`.

O token usa HS256, contém a identificação, o perfil e a versão da credencial no payload, além de `iss`, `aud`, `iat` e `jti`, e expira em oito horas. As rotas protegidas verificam assinatura, emissor, audiência e expiração e recarregam o usuário do banco, rejeitando contas inexistentes ou inativas e tokens de versões antigas; as regras por perfil continuam sendo aplicadas pelo backend. Desativar uma conta ou trocar a senha incrementa a versão da credencial e invalida suas sessões existentes. Logout apaga o cookie do browser. Não existe refresh token.

Para CSRF, as requisições com cookie que alteram dados (`POST`, `PUT`, `PATCH` e `DELETE`) devem enviar `Origin` correspondente a um valor explícito de `AUTH_ALLOWED_ORIGINS`; origem ausente ou não permitida é rejeitada. O login também rejeita uma origem informada que não esteja permitida. `SameSite=Lax` reduz o envio cross-site; para `SameSite=None`, `Secure=true` é obrigatório. CORS permite credenciais apenas para as origens explicitamente configuradas.

A senha é processada com HMAC-SHA384 usando `PASSWORD_PEPPER`, codificada em Base64 e armazenada com bcrypt usando custo 12. `SECRET_KEY` assina os tokens JWT; ambas as variáveis são obrigatórias e devem ser privadas e estáveis em cada ambiente.

`PATCH /api/auth/password` recebe `senha_atual` e `nova_senha`, valida a senha atual e grava a nova. A versão da credencial é incrementada, o que encerra as demais sessões do usuário; a sessão atual recebe um novo cookie. O BackOffice pode redefinir a senha de qualquer conta com `PATCH /api/backoffice/usuarios/{user_id}/senha`, informando apenas `nova_senha`.

A política de senha exige no mínimo oito caracteres, ao menos uma letra e um número e rejeita senhas comuns. Senhas existentes em hashes antigos (bcrypt sem o pepper) são aceitas e regravadas no formato atual no primeiro login bem-sucedido.

## Livros

### Criar

`POST /api/books` recebe `nome`/`Nome` (1–150 caracteres), `descricao`/`Descricao` (não vazia), `imagens`/`Imagens` (mínimo três) e `disponivel`/`Disponivel` (opcional, padrão `true`). Cada item tem `caminho`/`Caminho` e `ordem`/`Ordem` (inteiro maior ou igual a 1). O BackOffice também envia `id_usuario`/`IDUsuario` do escritor ativo; o escritor autenticado publica para si mesmo.

Os caminhos de imagem precisam apontar para arquivos existentes no armazenamento do backend e usar extensão JPEG, PNG ou WebP. Use as referências retornadas por `POST /api/books/images`.

### Atualizar

`PATCH /api/books/{book_id}` aceita qualquer combinação dos campos de livro em `snake_case` ou `PascalCase`. Campos omitidos não são alterados; se a lista de imagens for enviada, ela é substituída e deve conter ao menos três referências válidas. Escritores só podem editar os próprios livros.

### Resposta do livro

`BookResponse` contém `id_livro`, `nome`, `descricao`, `disponivel`, `autor` (`id_usuario`, `nome`), `imagens` (`id_imagem_livro`, `caminho`, `ordem`), `criado_em` e `atualizado_em`.

## Catálogo e autocomplete

`GET /api/books` aceita:

| Parâmetro | Tipo / limite | Padrão | Descrição |
| --- | --- | --- | --- |
| `nome` | string opcional | — | Busca parcial no nome do livro, sem diferenciar maiúsculas de minúsculas. |
| `autor` | string opcional | — | Busca parcial no nome do escritor, sem diferenciar maiúsculas de minúsculas. |
| `page` | inteiro >= 1 | `1` | Página. |
| `size` | inteiro de 1 a 100 | `20` | Tamanho da página. |

A resposta tem `items`, `total`, `page` e `size`. A listagem inclui somente livros disponíveis e é ordenada por nome e identificador.

`GET /api/books/autocomplete` requer `q` com pelo menos um caractere e aceita `limit` entre 1 e 20 (padrão `10`). A busca considera nome do livro ou do autor e retorna `id_livro`, `nome` e `autor`.

## Upload e formatos de imagem

`POST /api/books/images` recebe de 1 a 10 arquivos multipart no campo `files`. O limite mínimo de três imagens é aplicado ao livro no cadastro e sempre que sua lista de imagens é substituída; permitir uploads de uma imagem viabiliza adicionar imagens individualmente numa edição. Formatos aceitos: JPEG, PNG e WebP, detectados pelo conteúdo, não apenas pelo nome ou pelo MIME declarado. SVG, GIF, imagens animadas e arquivos inválidos são rejeitados.

| Limite | Valor |
| --- | --- |
| Tamanho por imagem | 10 MiB |
| Tamanho total por requisição | 30 MiB |
| Pixels por imagem | 25 milhões |
| Pixels totais por requisição | 50 milhões |
| Quantidade por requisição de upload | 1 a 10 |
| Quantidade mínima associada a um livro | 3 |

Os arquivos normalizados são gravados em `UPLOAD_DIR` e servidos por `/media/<arquivo>`. O banco guarda somente `caminho` e `ordem`.

## Favoritos

- Apenas `LEITOR` acessa as três rotas.
- `PUT /api/favorites/{book_id}` aceita livros disponíveis e retorna `204`; uma inclusão repetida também retorna `204`.
- `GET /api/favorites` retorna somente livros disponíveis associados ao usuário autenticado.
- `DELETE /api/favorites/{book_id}` retorna `204`; associação inexistente retorna `404`.
- Ao despublicar um livro, suas associações de favorito são removidas na mesma transação.

## Perfis e autorização

| Ação | Visitante | `LEITOR` | `ESCRITOR` | `BACKOFFICE` |
| --- | --- | --- | --- | --- |
| Consultar catálogo disponível | Sim | Sim | Sim | Sim |
| Consultar perfil ativo | Sim | Sim | Sim | Sim |
| Ver e-mail e situação da conta | Não | Próprio | Próprio | Qualquer |
| Consultar livros disponíveis de um perfil | Sim | Sim | Sim | Sim |
| Consultar livros indisponíveis de um perfil | Não | Não | Próprio | Qualquer |
| Gerenciar próprios favoritos | Não | Sim | Sim | Não |
| Publicar livro | Não | Não | Sim, para si | Sim, para escritor ativo |
| Ver área de publicações | Não | Não | Próprias | Todas |
| Editar livro | Não | Não | Próprio | Qualquer |
| Cadastrar escritores | Não | Não | Não | Sim |
| Listar usuários e alterar perfis de leitor/escritor | Não | Não | Não | Sim |
| Ativar/desativar outros usuários | Não | Não | Não | Sim |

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
| `DATABASE_URL` | URL SQLite ou PostgreSQL explícita; se omitida, PostgreSQL é montado de `POSTGRES_*` em `base.py`. | `sqlite:///./database/library.sqlite3` |
| `POSTGRES_DB` | Nome do banco usado para montar a URL PostgreSQL. | `library` |
| `POSTGRES_USER` | Usuário usado para montar a URL PostgreSQL. | `library` |
| `POSTGRES_PASSWORD` | Senha usada para montar a URL PostgreSQL. | `library-dev-password` |
| `UPLOAD_DIR` | Diretório dos arquivos de imagem. | `./uploads` |
| `SECRET_KEY` | Chave de assinatura JWT. Use valor privado fora do desenvolvimento local. | `troque-esta-chave-em-producao` no `.env.example` |
| `PASSWORD_PEPPER` | Pepper secreto aplicado às senhas antes do bcrypt. | `sua_chave_aleatoria_aqui` no `.env.example` |
| `AUTH_ALLOWED_ORIGINS` | Origens exatas permitidas por CORS e pela validação de origem CSRF, separadas por vírgula. | `http://localhost:4200` |
| `AUTH_COOKIE_SECURE` | Define o atributo `Secure`; habilite em produção/HTTPS. | `false` local, `true` em produção |
| `AUTH_COOKIE_SAMESITE` | Política `lax`, `strict` ou `none`; `none` exige cookie seguro. | `lax` |
| `ENVIRONMENT` | `production` ativa a validação obrigatória de configuração e desabilita `/docs`. | `development` |
| `TRUSTED_PROXY_HEADERS` | Usa `X-Forwarded-For` para identificar o IP do cliente; habilite apenas atrás de um proxy confiável. | `false` |
| `LOGIN_MAX_TENTATIVAS` | Tentativas de login por conta antes do bloqueio (`429`). | `5` |
| `LOGIN_JANELA_SEGUNDOS` | Duração da janela de bloqueio do login. | `900` |
| `LOGIN_MAX_TENTATIVAS_IP` | Tentativas de login por IP antes do bloqueio (`429`). | `30` |
| `REGISTER_MAX_CADASTROS` | Cadastros públicos por IP antes do bloqueio (`429`). | `60` |
| `BACKOFFICE_LOGIN` | Login do seed. | `admin` |
| `BACKOFFICE_EMAIL` | E-mail do seed. | `admin@livros.local` |
| `BACKOFFICE_PASSWORD` | Senha do seed; obrigatória e validada contra a política de senha em produção. | `troque-esta-senha-em-producao` no `.env.example` |
| `TEST_DATABASE_URL` | Banco de teste SQLite em memória ou PostgreSQL exclusivo `library_test`. | `sqlite://` |

O `.env.example` contém valores de desenvolvimento e usa SQLite localmente. O Docker Compose configura PostgreSQL e `UPLOAD_DIR=/app/uploads`. Não use valores de desenvolvimento em produção. Para desenvolvimento, use `http://localhost` tanto no frontend quanto na API e `SameSite=Lax`. Em produção, configure origens reais, HTTPS, `AUTH_COOKIE_SECURE=true` e um `SameSite` compatível com a hospedagem.

## Modelo de dados

| Tabela / modelo | Campos principais e relações |
| --- | --- |
| `Usuario` / `User` | `IDUsuario`, `Nome`, `Email`, `Login`, `SenhaHash`, `Perfil`, `Ativo`, `CredencialVersao`, `CriadoEm`. `CredencialVersao` é incrementada ao trocar a senha, redefinir a senha ou desativar a conta, invalidando os tokens JWT anteriores. |
| `Livro` / `Book` | `IDLivro`, `Nome`, `Descricao`, `Disponivel`, `IDUsuario`, `CriadoEm`, `AtualizadoEm`. |
| `ImagemLivro` / `BookImage` | `IDImagemLivro`, `IDLivro`, `Caminho`, `Ordem`. |
| `Favorito` / `Favorite` | `IDUsuario`, `IDLivro`, `CriadoEm`; chave primária composta `IDUsuario`, `IDLivro`. |

Em bancos vazios, o startup aplica os arquivos SQL versionados de `database/migrations/`. Em bancos preexistentes, a aplicação registra um baseline e migra o esquema legado uma vez, preservando os registros. Faça backup antes de atualizar um banco existente.
