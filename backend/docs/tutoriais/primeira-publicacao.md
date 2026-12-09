# Tutorial: publicar o primeiro livro

Este tutorial conduz por um fluxo completo: iniciar a API, autenticar o BackOffice, cadastrar um escritor, enviar imagens e publicar um livro disponível no catálogo.

## Pré-requisitos

- Python e `uv` instalados.
- Três arquivos de imagem locais em JPEG, PNG ou WebP, cada um com no máximo 10 MiB.
- Terminal aberto na pasta `backend/`.

Os valores de acesso abaixo são apenas os padrões locais de desenvolvimento. Não os use em produção.

## 1. Inicie a API

```bash
uv sync
cp .env.example .env
uv run --env-file .env uvicorn app.main:app --reload
```

Abra <http://127.0.0.1:8000/docs>. O servidor cria as tabelas e o usuário BackOffice inicial na primeira inicialização.

## 2. Autentique o BackOffice

No Swagger, execute `POST /api/auth/login` com as credenciais locais do `.env.example`:

```json
{
  "login": "admin",
  "senha": "Admin123!"
}
```

O login define o cookie HttpOnly `access_token`; ele não é incluído no corpo da resposta nem precisa ser copiado. Como o Swagger está servido pelo mesmo host da API, o navegador envia o cookie automaticamente nas chamadas protegidas. Confira a resposta do login para confirmar o usuário autenticado.

## 3. Cadastre um escritor

Execute `POST /api/backoffice/escritores`:

```json
{
  "nome": "Ana Escritora",
  "email": "ana@example.com",
  "login": "ana",
  "senha": "SenhaForte123"
}
```

Guarde o login e a senha: serão usados para autenticar o escritor.

O BackOffice pode promover leitores ativos pelo endpoint `POST /api/backoffice/usuarios/{user_id}/promover` e reverter escritores ativos para leitores pelo endpoint `POST /api/backoffice/usuarios/{user_id}/despromover`. As propriedades JSON aceitam `snake_case` ou `PascalCase`; este tutorial usa `snake_case`.

## 4. Autentique o escritor

Execute `POST /api/auth/login` com o login e a senha criados. O Swagger substitui o cookie de sessão pelo do escritor automaticamente.

## 5. Envie as imagens

Execute `POST /api/books/images`, selecione três arquivos no formulário multipart `files` e envie. O backend valida o conteúdo real e aceita JPEG, PNG e WebP. Copie da resposta os valores `caminho` e `ordem`.

O upload deve ser feito antes da publicação, pois os caminhos são validados contra os arquivos existentes no armazenamento do servidor.

## 6. Publique o livro

Execute `POST /api/books` e substitua os caminhos abaixo pelos retornados no passo anterior:

```json
{
  "nome": "A cidade das histórias",
  "descricao": "Uma aventura sobre livros e memória.",
  "disponivel": true,
  "imagens": [
    { "caminho": "/media/arquivo-1.jpg", "ordem": 1 },
    { "caminho": "/media/arquivo-2.png", "ordem": 2 },
    { "caminho": "/media/arquivo-3.webp", "ordem": 3 }
  ]
}
```

O escritor autenticado será definido como autor. Uma resposta `201` contém os dados do livro criado.

## 7. Confira o catálogo e uma imagem

Sem autenticação, execute `GET /api/books?nome=cidade` no Swagger. O livro disponível deve aparecer na lista. Abra uma das URLs retornadas, por exemplo `http://127.0.0.1:8000/media/arquivo-1.jpg`, para conferir a imagem servida pela API.

Para explorar outras tarefas, consulte os [guias práticos](../guias-praticos.md); os campos e códigos de resposta estão na [referência da API](../referencia-api.md).
