# Documentação detalhada da API

Esta página é o ponto de entrada para a documentação do backend. O conteúdo está organizado pelo modelo **Diátaxis**, separando materiais de aprendizado, procedimentos, referência técnica e explicações conceituais. As decisões arquiteturais registradas no projeto seguem **Architecture Decision Records (ADRs)**.

## Documentação Diátaxis

| Tipo | Para quem / quando usar | Documento |
| --- | --- | --- |
| Tutorial | Seguir um primeiro fluxo completo, do início da API até publicar e consultar um livro. | [Primeira publicação](./docs/tutoriais/primeira-publicacao.md) |
| Guias práticos | Resolver tarefas específicas como favoritos, filtros, upload, banco e testes. | [Guias práticos](./docs/guias-praticos.md) |
| Referência | Consultar rotas, parâmetros, formatos, limites, modelos e respostas. | [Referência da API](./docs/referencia-api.md) |
| Explicação | Entender arquitetura, domínio, armazenamento e limitações conhecidas. | [Arquitetura e conceitos](./docs/arquitetura-e-conceitos.md) |

O [índice da documentação](./docs/README.md) apresenta a estrutura completa e como navegar por ela.

## Decisões arquiteturais

As decisões registradas, com contexto, escolha, alternativas e consequências:

- [ADR 0001 — Bancos por ambiente](./docs/adr/0001-bancos-por-ambiente.md)
- [ADR 0002 — Armazenamento de imagens no sistema de arquivos](./docs/adr/0002-armazenamento-de-imagens.md)
- [ADR 0003 — Autenticação por JWT e autorização por perfil](./docs/adr/0003-autenticacao-e-perfis.md)
- [ADR 0004 — PostgreSQL obrigatório (substituída)](./docs/adr/0004-postgresql-only.md)
- [ADR 0005 — SQLite local e PostgreSQL opcional](./docs/adr/0005-sqlite-and-postgresql.md)

## Histórico da implementação

Este histórico registra etapas funcionais, não uma sequência de commits:

1. Requisitos organizados em cadastro de livros, catálogo, favoritos, área de escritor e BackOffice.
2. Modelos e persistência criados com SQLAlchemy, nomes de classes em inglês e contrato/banco em português.
3. Autenticação com JWT e bcrypt, regras de perfil e seed do BackOffice inicial.
4. Rotas para escritores, publicações, filtros, autocomplete e favoritos.
5. Upload com validação e normalização de imagens, persistência em disco e acesso público por `/media`.
6. Testes automatizados para fluxos da API, permissões, banco e armazenamento de imagens.
7. Gestão de contas no BackOffice, com promoção/despromoção, ativação/desativação e redefinição de senha.
8. Hardening de autenticação, proteção CSRF, limitação de tentativas, revogação de sessões e privacidade de perfis.
9. Suporte a SQLite local com migração de esquema e PostgreSQL opcional via Docker Compose.

Para o resumo por área da implementação, consulte [IMPLEMENTACAO.md](./IMPLEMENTACAO.md). Para executar o projeto e configurar o ambiente, consulte o [README do backend](./README.md).
