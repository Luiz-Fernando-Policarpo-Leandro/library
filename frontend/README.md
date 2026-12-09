# Entrelinhas — Front-end

Interface Angular da Plataforma de Publicação de Livros. O catálogo e as páginas de detalhe consomem a API FastAPI do diretório [`../backend`](../backend/README.md).

## Funcionalidades

- Catálogo público de livros disponíveis, com filtros por título e autor.
- Sugestões de livros e autores enquanto a pessoa digita.
- Paginação dos resultados.
- Página de detalhes com descrição, autoria e galeria de imagens.
- Login pela API com cookie HttpOnly; o JWT nunca é exposto ao JavaScript nem salvo no armazenamento do navegador.
- Área de perfil com informações pessoais e ações disponíveis para cada perfil.
- Gestão de publicações por escritores e BackOffice, incluindo imagens, disponibilidade e detalhes.
- Favoritos para leitores e escritores, com coração nos livros salvos; a lista é privada por usuário.
- Gestão de usuários no BackOffice, incluindo promoção, despromoção, ativação, desativação e redefinição de senha.
- Cadastro público de leitores e cadastro administrativo de escritores.
- Layout responsivo com CSS próprio, sem framework visual.

## Executar localmente

Pré-requisitos: Node.js 22.22.3+ (22.x), 24.15.0+ (24.x) ou 26+ com npm, conforme os requisitos do Angular CLI neste projeto. Node.js 25 não é suportado pelo CLI. Em um terminal, inicie a API seguindo as instruções do [README do backend](../backend/README.md). O front-end espera encontrá-la em `http://localhost:8000`.

As configurações `development`, `staging` e `production` usam, respectivamente, [`environment.development.ts`](./src/environments/environment.development.ts), [`environment.staging.ts`](./src/environments/environment.staging.ts) e [`environment.ts`](./src/environments/environment.ts). Para apontar um ambiente para outra instância, altere o `apiUrl` do arquivo correspondente. Esse valor é incluído no bundle público do navegador; não coloque segredos nele.

O Angular envia credenciais apenas para a origem configurada em `apiUrl`, restaura a sessão com `GET /api/auth/me` na inicialização e chama `POST /api/auth/logout` ao sair. O estado do usuário é mantido em um signal em memória. Em desenvolvimento, mantenha frontend e API no host `localhost` e configure o backend com `AUTH_ALLOWED_ORIGINS=http://localhost:4200`, `AUTH_COOKIE_SECURE=false` e `AUTH_COOKIE_SAMESITE=lax`. Em produção, sirva ambos por HTTPS, defina `AUTH_COOKIE_SECURE=true` e configure origens explícitas; `SameSite=None` só é aceito com cookie seguro.

As mutações autenticadas por cookie exigem `Origin` permitido pelo backend, além da política `SameSite`, como proteção CSRF. CORS com credenciais não usa wildcard de origem. Consulte a [referência de autenticação da API](../backend/docs/referencia-api.md#autenticação) para configuração, validade de oito horas e limitações do logout stateless.

Em outro terminal, a partir de `frontend/`:

```bash
npm ci
npm start
```

Use `npm start -- --configuration=staging` para executar o front-end apontando para a API de staging. Para gerar o build de um ambiente, use `npm run build -- --configuration=development`, `npm run build -- --configuration=staging` ou `npm run build -- --configuration=production`.

Abra <http://localhost:4200>. A API precisa estar disponível para carregar o catálogo e as sugestões. A documentação dos endpoints está em <http://localhost:8000/docs>.

## Executar com Docker

O Dockerfile compila a aplicação Angular em uma imagem Node.js e a serve com Nginx. Na configuração padrão, o container acessa a API pela URL `http://localhost:8000` no navegador.

Na raiz do repositório, para iniciar a aplicação completa com PostgreSQL, API e frontend, configure `backend/.env` com os valores obrigatórios `SECRET_KEY`, `PASSWORD_PEPPER` e `BACKOFFICE_PASSWORD` e execute:

```bash
docker compose --env-file backend/.env up --build
```

O frontend ficará disponível em <http://localhost:4200> e a API em <http://localhost:8000>. Para iniciar somente o frontend, com a API já disponível, execute `docker compose --env-file backend/.env up --build frontend`.

O endereço da API é definido durante o build por `FRONTEND_API_URL` (padrão `http://localhost:8000`). Para usar outra API, defina essa variável no ambiente ou em `backend/.env` antes de executar o Compose; ela deve ser uma URL acessível pelo navegador, e não o nome interno de um serviço Docker. Se a origem do frontend também mudar, ajuste `AUTH_ALLOWED_ORIGINS` no backend para corresponder a ela. Para parar os containers, execute `docker compose --env-file backend/.env down` na raiz do repositório.

## Rotas

- `/` — catálogo, filtros, autocomplete e paginação.
- `/login` — autenticação de usuários.
- `/perfil` — dados da conta autenticada.
- `/cadastro` — cadastro de leitor.
- `/favoritos` — favoritos do leitor ou escritor autenticado.
- `/meus-livros` — publicações do escritor autenticado.
- `/backoffice/livros` — gestão de todas as publicações.
- `/backoffice/usuarios` — gestão de usuários, perfis e situação das contas.
- `/backoffice/escritores/novo` — cadastro de escritor.
- `/livros/novo` e `/livros/:id/editar` — criação e edição de publicações.
- `/livros/:id` — detalhes de livro.

As rotas administrativas e de favoritos verificam o perfil no Angular para navegação e experiência do usuário; as permissões, a situação da conta e a propriedade das publicações são validadas novamente pelo backend. Apenas o BackOffice pode consultar perfis inativos.

## Verificação

```bash
npm run build
npm test -- --watch=false
```
