# How-to guides

Guias orientados a tarefas. Para aprender o fluxo completo de publicação pela primeira vez, consulte o [tutorial](./tutoriais/primeira-publicacao.md).

## Consultar o catálogo

O catálogo é público e pode ser chamado sem token:

```bash
curl "http://127.0.0.1:8000/api/books?nome=aventura&autor=ana&page=1&size=20"
```

Os filtros de nome e autor podem ser usados separadamente ou juntos. Para autocomplete por título ou nome do autor:

```bash
curl "http://127.0.0.1:8000/api/books/autocomplete?q=ana&limit=10"
```

Detalhes de parâmetros e limites estão na [referência](./referencia-api.md#catálogo-e-autocomplete).

## Adicionar ou remover um favorito

1. Cadastre um leitor em `POST /api/auth/register` ou autentique um leitor existente em `POST /api/auth/login`.
2. Salve o cookie da resposta de login em um cookie jar local (o JWT não é retornado no corpo):

   ```bash
   curl -c /tmp/entrelinhas-cookies.txt \
     -H "Content-Type: application/json" \
     -d '{"login":"SEU_LOGIN","senha":"SUA_SENHA"}' \
     http://127.0.0.1:8000/api/auth/login
   ```

   Nas operações abaixo, envie o cookie jar e a origem local autorizada. O arquivo contém credenciais de sessão: não o compartilhe nem o adicione ao Git.
3. Adicione um livro disponível:

   ```bash
   curl -X PUT http://127.0.0.1:8000/api/favorites/ID_DO_LIVRO \
     -H "Origin: http://localhost:4200" \
     -b /tmp/entrelinhas-cookies.txt
   ```

4. Consulte a lista pessoal:

   ```bash
   curl http://127.0.0.1:8000/api/favorites \
     -b /tmp/entrelinhas-cookies.txt
   ```

5. Remova a associação:

   ```bash
   curl -X DELETE http://127.0.0.1:8000/api/favorites/ID_DO_LIVRO \
     -H "Origin: http://localhost:4200" \
     -b /tmp/entrelinhas-cookies.txt
   ```

Substitua `ID_DO_LIVRO` por um identificador existente. Leitores e escritores autenticados podem gerenciar seus próprios favoritos; o BackOffice não tem acesso a esse recurso.

## Configurar o diretório de imagens

Defina `UPLOAD_DIR` antes de iniciar a API. Localmente, `./uploads` é relativo ao diretório de trabalho do processo. O endpoint `/media` serve os arquivos desse mesmo diretório. No Docker Compose, a aplicação usa `/app/uploads`, montado no volume `book_images_data`.

Se alterar `UPLOAD_DIR`, mantenha o diretório persistente entre reinicializações e garanta que o processo da API tenha permissão de escrita. Para os nomes e valores das variáveis, consulte a [referência de configuração](./referencia-api.md#configuração).

## Rodar testes com segurança

Na primeira execução, a partir de `backend/`, instale as dependências e execute os testes em SQLite em memória:

```bash
uv sync
uv run --env-file .env.example python -m pytest -q
```

Para validar também PostgreSQL, inicie o banco do Compose, configure `TEST_DATABASE_URL` no `.env` para apontar a `library_test` e execute:

```bash
docker compose -f ../compose.yaml --env-file .env up -d db
uv run --env-file .env python -m pytest -q
```

O `conftest` aceita SQLite somente em memória e PostgreSQL somente no banco `library_test`; a suíte apaga e recria as tabelas do banco de teste. Nunca aponte `TEST_DATABASE_URL` para dados que queira preservar. Consulte também a seção [Testes no README](../README.md#testes).

## Usar PostgreSQL pelo Docker Compose

Na raiz do repositório, execute:

```bash
docker compose --env-file backend/.env up --build
```

O Compose inicia o PostgreSQL, a API e o frontend. A API fica disponível em `http://127.0.0.1:8000`, o frontend em `http://127.0.0.1:4200` e o PostgreSQL é publicado localmente na porta `5431`. Configure os valores de acesso por variáveis de ambiente em vez de usar os valores de desenvolvimento do Compose fora de ambiente local.

## Alterar disponibilidade de um livro

Autentique-se como escritor proprietário ou BackOffice e envie um `PATCH` com o campo:

```json
{
  "disponivel": false
}
```

Um escritor não pode alterar publicações de outro escritor. Livros indisponíveis deixam de aparecer no catálogo público e não podem ser adicionados a favoritos.
