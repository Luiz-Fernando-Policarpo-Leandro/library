# Entrelinhas — Front-end

Interface Angular da Plataforma de Publicação de Livros. O catálogo e as páginas de detalhe consomem a API FastAPI do diretório [`../backend`](../backend/README.md).

## Funcionalidades

- Catálogo público de livros disponíveis, com filtros por título e autor.
- Sugestões de livros e autores enquanto a pessoa digita.
- Paginação dos resultados.
- Página de detalhes com descrição, autoria e galeria de imagens.
- Layout responsivo com CSS próprio, sem framework visual.

## Executar localmente

Pré-requisitos: Node.js e npm. Em um terminal, inicie a API seguindo as instruções do [README do backend](../backend/README.md). O front-end espera encontrá-la em `http://localhost:8000`.

Em outro terminal, a partir de `frontend/`:

```bash
npm install
npm start
```

Abra <http://localhost:4200>. A API precisa estar disponível para carregar o catálogo e as sugestões. A documentação dos endpoints está em <http://localhost:8000/docs>.

## Rotas

- `/` — catálogo, filtros, autocomplete e paginação.
- `/livros/:id` — detalhes do livro selecionado.

A API atual não oferece uma rota pública para consultar um livro pelo identificador. Quando a página de detalhes é aberta diretamente, o cliente procura o livro nas páginas do catálogo público; ao navegar a partir do catálogo, reutiliza o livro já carregado.

## Verificação

```bash
npm run build
npm test -- --watch=false
```
