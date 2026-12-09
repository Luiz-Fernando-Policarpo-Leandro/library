# Architecture Decision Records

Este diretório registra decisões arquiteturais relevantes do backend. Cada ADR descreve o contexto, a decisão adotada, alternativas consideradas e consequências. Os registros são retrospectivos quando a decisão já estava implementada antes da documentação.

| ADR | Decisão | Status |
| --- | --- | --- |
| [0001](./0001-bancos-por-ambiente.md) | SQLite local/testes e PostgreSQL no Compose | Substituída e parcialmente retomada |
| [0002](./0002-armazenamento-de-imagens.md) | Imagens no sistema de arquivos, referências no banco | Aceita |
| [0003](./0003-autenticacao-e-perfis.md) | JWT em cookie HttpOnly, bcrypt e autorização por perfil | Aceita |
| [0004](./0004-postgresql-only.md) | PostgreSQL obrigatório e bancos separados para aplicação/testes | Substituída |
| [0005](./0005-sqlite-and-postgresql.md) | SQLite local e PostgreSQL opcional no Compose | Aceita |
