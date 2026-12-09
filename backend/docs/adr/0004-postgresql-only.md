# ADR 0004: PostgreSQL obrigatório

- **Status:** Substituída por [ADR 0005](./0005-sqlite-and-postgresql.md)
- **Registrada em:** 2026-12-06

## Contexto

O desafio exige SQLite e apresenta PostgreSQL como diferencial opcional. O projeto escolhe esse diferencial; testes e aplicação devem usar PostgreSQL, mas a suíte nunca pode apagar dados de produção.

## Decisão

- Usar PostgreSQL como único backend suportado pela aplicação.
- Manter `library` para a aplicação e `library_test` como banco dedicado para testes.
- Usar tabelas e colunas singulares em `PascalCase`, como definido nos arquivos SQL de `database/migrations/`.
- Aceitar requisições JSON em `PascalCase` e `snake_case`; manter respostas JSON em `snake_case`.
- Exigir que `TEST_DATABASE_URL` use PostgreSQL e o nome exato `library_test`; a suíte falha imediatamente se essas condições não forem atendidas.
- Criar `library_test` na inicialização de um volume PostgreSQL novo pelo Compose.

## Consequências

- O PostgreSQL precisa estar disponível para executar a aplicação e a suíte de testes.
- Os testes recriam as tabelas em `library_test`; a validação do nome do banco evita que atinjam a base `library`.
- SQLite não é aceito em `DATABASE_URL` nem em `TEST_DATABASE_URL`.
