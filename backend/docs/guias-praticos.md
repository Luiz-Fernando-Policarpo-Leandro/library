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

Substitua `ID_DO_LIVRO` por um identificador existente. Somente leitores podem gerenciar favoritos.

## Configurar o diretório de imagens

Defina `UPLOAD_DIR` antes de iniciar a API. Localmente, `./uploads` é relativo ao diretório de trabalho do processo. O endpoint `/media` serve os arquivos desse mesmo diretório. No Docker Compose, a aplicação usa `/app/uploads`, montado no volume `book_images_data`.

Se alterar `UPLOAD_DIR`, mantenha o diretório persistente entre reinicializações e garanta que o processo da API tenha permissão de escrita. Para os nomes e valores das variáveis, consulte a [referência de configuração](./referencia-api.md#configuração).

## Rodar testes com segurança

Na primeira execução, a partir de `backend/`, crie o `.env` se ainda não existir, instale as dependências e inicie o PostgreSQL:

```bash
cp .env.example .env
uv sync
docker compose up -d db
uv run --env-file .env python -m pytest -q
```

Se o volume PostgreSQL já existia antes da criação de `library_test`, crie o banco uma vez com:

```bash
docker compose exec db sh -c 'createdb -U "$POSTGRES_USER" library_test'
```

`TEST_DATABASE_URL` deve apontar para `library_test`. A suíte recusa SQLite e qualquer outro nome de banco e apaga/recria as tabelas de `library_test` durante os testes. Não aponte essa variável para `library` nem para dados que queira preservar. Consulte também a seção [Testes no README](../README.md#testes).

## Usar PostgreSQL pelo Docker Compose

Na pasta `backend/`, execute:

```bash
docker compose up --build
```

O Compose inicia o PostgreSQL e a API. A API fica disponível em `http://127.0.0.1:8000`; o PostgreSQL é publicado localmente na porta `5431`. Configure os valores de acesso por variáveis de ambiente em vez de usar os valores de desenvolvimento do Compose fora de ambiente local.

## Alterar disponibilidade de um livro

Autentique-se como escritor proprietário ou BackOffice e envie um `PATCH` com o campo:

```json
{
  "disponivel": false
}
```

Um escritor não pode alterar publicações de outro escritor. Livros indisponíveis deixam de aparecer no catálogo público e não podem ser adicionados a favoritos.
