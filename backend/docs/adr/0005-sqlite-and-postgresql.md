# ADR 0005: SQLite local e PostgreSQL opcional

- **Status:** Aceita
- **Registrada em:** 2026-12-08

## Contexto

O desafio exige SQLite e apresenta PostgreSQL como diferencial opcional. A decisão anterior de usar exclusivamente PostgreSQL impedia a execução do modo obrigatório do desafio.

## Decisão

- Suportar SQLite e PostgreSQL por meio de `DATABASE_URL`.
- Usar SQLite em `database/library.sqlite3` por padrão na execução local.
- Se `DATABASE_URL` não estiver definida, montar em `base.py` a URL PostgreSQL com `POSTGRES_USER`, `POSTGRES_PASSWORD` e `POSTGRES_DB`, usando o host `db`.
- Passar os valores `POSTGRES_*` ao serviço da API pelo Docker Compose, sem configurar nele a URL completa.
- Criar o esquema SQLite a partir dos modelos SQLAlchemy durante o startup.
- Manter PostgreSQL como opção no Docker Compose, com as migrações SQL versionadas existentes.
- Usar SQLite em memória como banco de testes padrão; permitir PostgreSQL para testes somente no banco dedicado `library_test`.
- Não migrar automaticamente o arquivo legado `database/app.db`.

## Consequências

- A configuração SQLite ativa as chaves estrangeiras do SQLite explicitamente.
- O ciclo de inicialização e os testes cobrem SQLite; os arquivos SQL em `database/migrations/` permanecem específicos para PostgreSQL.
- A migração de compatibilidade de esquemas antigos continua restrita ao PostgreSQL. Bancos legados SQLite precisam ser migrados separadamente antes de serem reutilizados.
- A configuração SQLite local não exige que Docker ou PostgreSQL estejam ativos.
