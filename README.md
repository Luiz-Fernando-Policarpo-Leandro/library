# Entrelinhas — Plataforma de Publicação de Livros

Aplicação full-stack para publicação e descoberta de livros. O backend é uma API FastAPI independente do frontend Angular. O enunciado de referência está em [Teste_Desenvolvedor_FullStack.md](./Teste_Desenvolvedor_FullStack.md).

## Funcionalidades

- Catálogo público com busca por título e autor, autocomplete e paginação.
- Publicação de livros com pelo menos três imagens, controle de disponibilidade e galeria.
- Perfis de leitor, escritor e BackOffice com permissões verificadas pela API.
- Escritores gerenciam os próprios livros; o BackOffice cadastra escritores e administra publicações.
- Leitores e escritores autenticados podem favoritar livros e consultar sua própria lista. O BackOffice não tem acesso a favoritos.
- O BackOffice pode promover/despromover leitores e escritores e ativar/desativar outras contas.
- Autenticação por cookie HttpOnly, senhas com hash e testes automatizados.
- SQLite para execução local; PostgreSQL opcional via Docker Compose.

## Tecnologias

| Camada | Tecnologia |
| --- | --- |
| Backend | Python 3.14+, FastAPI, SQLAlchemy |
| Frontend | Angular, TypeScript |
| Banco local | SQLite |
| Banco opcional | PostgreSQL via Docker Compose |

O projeto mantém a separação de responsabilidades: regras de negócio, validação e autorização são aplicadas no backend; o frontend fornece a interface responsiva.

## Executar localmente

Pré-requisitos: Python 3.14+, [uv](https://docs.astral.sh/uv/) e Node.js 22.22.3+ (22.x), 24.15.0+ (24.x) ou 26+ com npm. Essas versões de Node são as aceitas pelo Angular CLI do projeto. Em um terminal, prepare a API:

```bash
cd backend
uv sync
cp .env.example .env
```

Edite `backend/.env` e defina uma senha para `BACKOFFICE_PASSWORD` antes do primeiro início. Em seguida, inicie o backend:

```bash
uv run --env-file .env uvicorn app.main:app --reload
```

Em outro terminal, inicie o frontend:

```bash
cd frontend
npm ci
npm start
```

A aplicação fica em <http://localhost:4200>; a API fica em <http://localhost:8000>. A documentação interativa da API está em <http://localhost:8000/docs> e <http://localhost:8000/redoc>.

### Conta inicial do BackOffice

O seed usa `BACKOFFICE_LOGIN=admin`, `BACKOFFICE_EMAIL=admin@livros.local` e a senha definida em `BACKOFFICE_PASSWORD`. O valor no `.env.example` é apenas um placeholder; substitua-o por uma senha local antes de iniciar. Se `BACKOFFICE_PASSWORD` não estiver definida no ambiente de desenvolvimento, o seed ainda usa o fallback `Admin123!`. Esse fallback é previsível e não deve ser usado fora de desenvolvimento. O Compose exige que a variável seja definida.

O seed só cria a conta quando o login configurado ainda não existe. Para alterar a senha de uma conta já criada, use `backend/scripts/reset_admin_password.py`.

### Executar com PostgreSQL

O Docker Compose inicia PostgreSQL, API e frontend. Configure as variáveis exigidas em `backend/.env` (`SECRET_KEY`, `PASSWORD_PEPPER` e `BACKOFFICE_PASSWORD`) e execute:

```bash
docker compose --env-file backend/.env up --build
```

Execute o comando na raiz do repositório. O frontend fica disponível em <http://localhost:4200> e a API em <http://localhost:8000>. SQLite permanece como a configuração local padrão; no Compose, a API monta sua URL PostgreSQL a partir de `POSTGRES_*`. Para alterar a URL da API usada pelo frontend, defina `FRONTEND_API_URL` no ambiente ou em `backend/.env` antes do build.

## Testes e build

Backend, a partir de `backend/`:

```bash
uv run --env-file .env.example python -m pytest -q
```

Frontend, a partir de `frontend/`:

```bash
npm test -- --watch=false
npm run build
```

## Aderência ao desafio e observações

- Os requisitos funcionais obrigatórios de catálogo, filtros, autocomplete, livros, imagens, perfis, autorização e área do escritor estão implementados.
- **Extensão em relação ao enunciado:** o desafio limita favoritos a leitores; nesta versão, escritores também podem favoritar por solicitação do usuário. Cada conta só acessa os próprios favoritos.
- Os diferenciais D1 (API em Docker Compose) e D2 (PostgreSQL opcional) estão disponíveis. O D3 (documentação formal em PDF conforme ISO/IEC/IEEE 15026-4) não foi produzido; é opcional no enunciado.
- O repositório remoto configurado é [Luiz-Fernando-Policarpo-Leandro/library](https://github.com/Luiz-Fernando-Policarpo-Leandro/library). Antes do envio, confirme que as alterações locais foram commitadas e enviadas ao GitHub.

## Documentação

- [Backend: configuração, execução, credenciais e endpoints](./backend/README.md)
- [Frontend: rotas, configuração e comandos](./frontend/README.md)
- [Referência da API](./backend/docs/referencia-api.md)
- [Arquitetura e conceitos](./backend/docs/arquitetura-e-conceitos.md)
- [Guias práticos](./backend/docs/guias-praticos.md)
- [ADRs](./backend/docs/adr/README.md)
