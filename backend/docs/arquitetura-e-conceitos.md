# Explicações: arquitetura e domínio

Este documento explica conceitos e razões por trás da implementação. Para comandos e tarefas, use os [guias práticos](./guias-praticos.md); para contratos exatos, consulte a [referência](./referencia-api.md).

## Limites entre camadas

O backend é uma API FastAPI independente do frontend. As responsabilidades estão organizadas em:

| Camada | Papel |
| --- | --- |
| `app/routers/` | Converte requisições HTTP em operações, injeta sessão/usuário e aplica autorização. |
| `app/schemas/` | Valida dados de entrada e estrutura as respostas com Pydantic. |
| `app/models/` | Define entidades SQLAlchemy e relacionamentos persistidos. |
| `app/services/` | Centraliza lógica compartilhada, como armazenamento de imagens e criação de usuários. |
| `app/core/` | Autenticação, segurança e utilitários transversais. |
| `app/database/` | Engine, sessões, metadados e seed inicial. |

As regras de negócio ficam no servidor para que não dependam das validações do frontend.

## Perfis e propriedade dos livros

Visitantes só consultam publicações disponíveis. Leitores são cadastrados publicamente e leitores e escritores gerenciam os próprios favoritos. Escritores são criados pelo BackOffice e as publicações feitas por eles ficam vinculadas ao usuário autenticado. BackOffice pode criar uma publicação para um escritor ativo, editar qualquer livro e ativar ou desativar outras contas. Perfis inativos e perfis BackOffice só podem ser consultados pelo BackOffice, inclusive por ID.

A autorização é checada na API em cada rota protegida. A propriedade é verificada no backend: um escritor só edita o livro cujo `id_usuario` é o seu. A disponibilidade é diferente de propriedade: um escritor ainda pode listar as próprias obras indisponíveis, mas elas não aparecem no catálogo público nem podem ser adicionadas aos favoritos.

## Modelo de dados e integridade

`User` relaciona-se a muitos livros; cada `Book` tem um autor e muitas imagens; `Favorite` associa usuários e livros. Uma chave primária composta em favoritos impede duplicatas no banco, além da verificação na rota. Chaves estrangeiras asseguram que as referências apontem a entidades existentes.

Os nomes das classes Python e atributos ORM estão em inglês e `snake_case`, respectivamente. Tabelas e colunas SQL seguem `PascalCase` conforme o modelo do desafio. A API aceita campos de requisição em `PascalCase` ou `snake_case` e responde em `snake_case`.

## Por que as imagens ficam fora do banco

O banco persiste `caminho` e `ordem`, enquanto os bytes são escritos no diretório `UPLOAD_DIR`. A API publica esse diretório pela rota estática `/media`. Assim, o catálogo pode carregar imagens sem armazenar binários em colunas SQL, e um volume Docker pode persistir arquivos separadamente do PostgreSQL.

O envio valida o conteúdo com Pillow, normaliza formatos suportados, cria nomes aleatórios e escreve os arquivos. O cadastro/edição aceita somente referências de arquivos existentes no armazenamento e com extensão permitida. Essa segunda validação evita associar ao livro uma URL externa ou um caminho local inexistente. O formulário Angular permite selecionar e ordenar imagens, envia os arquivos e associa as referências devolvidas à publicação.

O armazenamento local simplifica a execução, mas vincula a disponibilidade das imagens à persistência do disco/volume. Em múltiplas réplicas, todas precisam acessar o mesmo armazenamento. Arquivos substituídos ou não associados não são limpos automaticamente.

## Persistência e ambientes

SQLite é o banco padrão para execução local e testes em memória. `DATABASE_URL` pode apontar para um arquivo SQLite ou PostgreSQL; se não for definida, `base.py` monta a URL PostgreSQL a partir de `POSTGRES_USER`, `POSTGRES_PASSWORD` e `POSTGRES_DB`, usando o host `db`. O Docker Compose fornece essas variáveis à API. Os testes aceitam SQLite em memória ou, quando se deseja validar o comportamento PostgreSQL, exclusivamente o banco `library_test`.

Durante o `lifespan`, SQLite cria as tabelas a partir dos modelos SQLAlchemy; o arquivo padrão é `database/library.sqlite3`. PostgreSQL aplica os arquivos SQL de `database/migrations/` e registra cada versão em `schema_migrations`. Em bancos PostgreSQL existentes sem histórico, registra o esquema inicial como baseline para não recriar tabelas; migra o esquema legado e cria tabelas ausentes uma vez, marcando a compatibilidade concluída. Nos startups seguintes, essa conversão não é repetida.

## Autenticação e sessão

O login cria um JWT assinado com HS256, validade de oito horas, e o envia em um cookie HttpOnly persistente. O Angular recupera a sessão por `/api/auth/me`; o JavaScript não lê nem armazena o token. O logout remove o cookie, sem revogar um token copiado antes da expiração; trocar ou redefinir a senha e desativar a conta invalidam tokens existentes por meio da versão da credencial. Não há refresh token. A senha é preparada com HMAC-SHA384 usando `PASSWORD_PEPPER`, codificada em Base64 e armazenada com bcrypt com custo 12. `SECRET_KEY` assina e valida os tokens JWT.

Em cada requisição protegida, o backend valida a assinatura e expiração e carrega novamente o usuário do banco; portanto, estado ativo e perfil são consultados no servidor e alterações de perfil ou desativação têm efeito imediato. CORS permite apenas origens explicitamente configuradas. Requisições de escrita autenticadas por cookie validam também o cabeçalho `Origin`, além da política `SameSite`.

## Limitações conhecidas

- Quando um livro é despublicado, os favoritos associados são removidos; livros indisponíveis não podem ser favoritados.
- Não há endpoint para excluir livros; a visibilidade é controlada por `disponivel`.
- `schema.py` cobre a transição de esquemas legados; alterações futuras devem ser adicionadas como novas migrations SQL versionadas. Não há limpeza automática de imagens órfãs.
- Armazenamento em disco local não é compartilhado automaticamente entre réplicas da API.
