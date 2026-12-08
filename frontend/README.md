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
- Lista de favoritos para leitores e gestão de usuários/promoção de leitores para o BackOffice.
- Cadastro público de leitores e cadastro administrativo de escritores.
- Layout responsivo com CSS próprio, sem framework visual.

## Executar localmente

Pré-requisitos: Node.js e npm. Em um terminal, inicie a API seguindo as instruções do [README do backend](../backend/README.md). O front-end espera encontrá-la em `http://localhost:8000`.

As configurações `development`, `staging` e `production` usam, respectivamente, [`environment.development.ts`](./src/environments/environment.development.ts), [`environment.staging.ts`](./src/environments/environment.staging.ts) e [`environment.ts`](./src/environments/environment.ts). Para apontar um ambiente para outra instância, altere o `apiUrl` do arquivo correspondente. Esse valor é incluído no bundle público do navegador; não coloque segredos nele.

O Angular envia credenciais apenas para a origem configurada em `apiUrl`, restaura a sessão com `GET /api/auth/me` na inicialização e chama `POST /api/auth/logout` ao sair. O estado do usuário é mantido em um signal em memória. Em desenvolvimento, mantenha frontend e API no host `localhost` e configure o backend com `AUTH_ALLOWED_ORIGINS=http://localhost:4200`, `AUTH_COOKIE_SECURE=false` e `AUTH_COOKIE_SAMESITE=lax`. Em produção, sirva ambos por HTTPS, defina `AUTH_COOKIE_SECURE=true` e configure origens explícitas; `SameSite=None` só é aceito com cookie seguro.

As mutações autenticadas por cookie exigem `Origin` permitido pelo backend, além da política `SameSite`, como proteção CSRF. CORS com credenciais não usa wildcard de origem. Consulte a [referência de autenticação da API](../backend/docs/referencia-api.md#autenticação) para configuração, validade de oito horas e limitações do logout stateless.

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
- `/perfil` — dados da conta autenticada.
- `/cadastro` — cadastro de leitor.
- `/favoritos` — favoritos do leitor autenticado.
- `/meus-livros` — publicações do escritor autenticado.
- `/backoffice/livros` — gestão de todas as publicações.
- `/backoffice/usuarios` — gestão e promoção de usuários.
- `/backoffice/escritores/novo` — cadastro de escritor.
- `/livros/novo` e `/livros/:id/editar` — criação e edição de publicações.
- `/livros/:id` — detalhes de livro.

As rotas administrativas e de favoritos verificam o perfil no Angular para navegação e experiência do usuário; as permissões e a propriedade das publicações são validadas novamente pelo backend.

## Verificação

```bash
npm run build
npm test -- --watch=false
```
