# Entrelinhas — Front-end

Interface Angular da Plataforma de Publicação de Livros. O catálogo e as páginas de detalhe consomem a API FastAPI do diretório [`../backend`](../backend/README.md).

## Funcionalidades

- Catálogo público de livros disponíveis, com filtros por título e autor.
- Sugestões de livros e autores enquanto a pessoa digita.
- Paginação dos resultados.
- Página de detalhes com descrição, autoria e galeria de imagens.
- Login pela API; o JWT fica somente em memória e não é salvo no armazenamento do navegador.
- Área de perfil com nome, tipo de usuário e opção para encerrar a sessão.
- Página `/perfil` com dados da conta autenticada.
- Layout responsivo com CSS próprio, sem framework visual.

## Executar localmente

Pré-requisitos: Node.js e npm. Em um terminal, inicie a API seguindo as instruções do [README do backend](../backend/README.md). O front-end espera encontrá-la em `http://localhost:8000`.

As configurações `development`, `staging` e `production` usam, respectivamente, [`environment.development.ts`](./src/environments/environment.development.ts), [`environment.staging.ts`](./src/environments/environment.staging.ts) e [`environment.ts`](./src/environments/environment.ts). Para apontar um ambiente para outra instância, altere o `apiUrl` do arquivo correspondente. Esse valor é incluído no bundle público do navegador; não coloque segredos nele.

Em outro terminal, a partir de `frontend/`:

```bash
npm install
npm start
```

Use `npm start -- --configuration=staging` para executar o front-end apontando para a API de staging. Para gerar o build de um ambiente, use `npm run build -- --configuration=development`, `npm run build -- --configuration=staging` ou `npm run build -- --configuration=production`.

Abra <http://localhost:4200>. A API precisa estar disponível para carregar o catálogo e as sugestões. A documentação dos endpoints está em <http://localhost:8000/docs>.

## Rotas

- `/` — catálogo, filtros, autocomplete e paginação.
- `/login` — autenticação de usuários.
- `/perfil` — dados da conta durante a sessão autenticada.
- `/livros/:id` — detalhes do livro selecionado.

A API atual não oferece uma rota pública para consultar um livro pelo identificador. Quando a página de detalhes é aberta diretamente, o cliente procura o livro nas páginas do catálogo público; ao navegar a partir do catálogo, reutiliza o livro já carregado.

## Verificação

```bash
npm run build
npm test -- --watch=false
```
