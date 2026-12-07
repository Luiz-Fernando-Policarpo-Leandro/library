# ADR 0001: bancos por ambiente

- **Status:** Substituída pela [ADR 0004](./0004-postgresql-only.md)
- **Registrada em:** 2026-12-05 (documentação retrospectiva)

## Contexto

O desafio exige SQLite. O projeto também disponibiliza PostgreSQL no Docker Compose, e os testes precisam executar sem alterar o banco de desenvolvimento. A conexão é selecionada por `DATABASE_URL`.

## Decisão

- Usar SQLite como padrão para desenvolvimento local e como banco temporário dos testes.
- Usar PostgreSQL na configuração Docker Compose.
- Permitir selecionar o banco da aplicação por `DATABASE_URL` e o banco de testes por `TEST_DATABASE_URL`.
- Criar as tabelas com `Base.metadata.create_all()` na inicialização.

## Alternativas não adotadas

- Usar somente SQLite em todos os ambientes.
- Usar PostgreSQL também para a execução local e testes.
- Criar migrações versionadas desde o início.

## Consequências

- Execução local e testes isolados exigem pouca configuração; PostgreSQL permanece disponível para a execução containerizada.
- Testes em SQLite não garantem comportamento idêntico em PostgreSQL. A suíte pode usar `TEST_DATABASE_URL` apontando para um banco dedicado, descartável.
- A configuração SQLite ativa foreign keys explicitamente.
- `create_all()` não versiona alterações de esquema; bancos persistentes precisarão de uma estratégia de migração antes de mudanças de modelo mais complexas.
