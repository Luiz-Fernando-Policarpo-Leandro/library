"""Migração de esquema para bancos SQLite.

O SQLite não executa os arquivos SQL de ``database/migrations`` (que usam
sintaxe do PostgreSQL) e o ``CREATE TABLE`` do SQLAlchemy não altera tabelas
existentes. Estas rotinas cobrem os dois casos:

1. Renomear/copiar as tabelas legadas (``usuarios``, ``livros``, ...) para os
   nomes atuais (``Usuario``, ``Livro``, ...), preservando os dados.
2. Adicionar colunas que passaram a existir depois da criação do banco.
"""

from sqlalchemy import Engine, inspect, text

_LEGACY_TABLE_MAP = {
    "usuarios": "Usuario",
    "livros": "Livro",
    "favoritos": "Favorito",
    "imagens_livro": "ImagemLivro",
}

_COPY_COLUMNS = {
    "Usuario": (
        "IDUsuario",
        "Nome",
        "Email",
        "Login",
        "SenhaHash",
        "Perfil",
        "Ativo",
        "CriadoEm",
    ),
    "Livro": (
        "IDLivro",
        "Nome",
        "Descricao",
        "Disponivel",
        "IDUsuario",
        "CriadoEm",
        "AtualizadoEm",
    ),
    "Favorito": ("IDUsuario", "IDLivro", "CriadoEm"),
    "ImagemLivro": ("IDImagemLivro", "IDLivro", "Caminho", "Ordem"),
}

_UNIQUE_INDEXES = (
    ("UK_Usuario_Email", "Usuario", ("Email",)),
    ("UK_Usuario_Login", "Usuario", ("Login",)),
    ("UK_ImagemLivro_Ordem", "ImagemLivro", ("IDLivro", "Ordem")),
)


def _quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def _table_is_empty(connection, table: str) -> bool:
    count = connection.execute(
        text(f"SELECT COUNT(*) FROM {_quote(table)}")
    ).scalar_one()
    return count == 0


def _copy_rows(connection, legacy_table: str, target_table: str) -> None:
    columns = _COPY_COLUMNS[target_table]
    columns_sql = ", ".join(_quote(column) for column in columns)
    connection.exec_driver_sql(
        f"INSERT INTO {_quote(target_table)} ({columns_sql}) "
        f"SELECT {columns_sql} FROM {_quote(legacy_table)}"
    )


def migrate_legacy_sqlite_schema(engine: Engine) -> None:
    """Renomeia as tabelas legadas ou copia os dados para as tabelas atuais."""
    with engine.begin() as connection:
        inspector = inspect(connection)
        existing_tables = set(inspector.get_table_names())

        for legacy_table, target_table in _LEGACY_TABLE_MAP.items():
            if legacy_table not in existing_tables:
                continue

            if target_table not in existing_tables:
                connection.exec_driver_sql(
                    f"ALTER TABLE {_quote(legacy_table)} RENAME TO {_quote(target_table)}"
                )
                existing_tables.discard(legacy_table)
                existing_tables.add(target_table)
                continue

            if _table_is_empty(connection, target_table):
                _copy_rows(connection, legacy_table, target_table)
                connection.exec_driver_sql(
                    f"ALTER TABLE {_quote(legacy_table)} "
                    f"RENAME TO {_quote(legacy_table + '_legacy')}"
                )
                existing_tables.discard(legacy_table)
                existing_tables.add(legacy_table + "_legacy")
                continue

            raise RuntimeError(
                f"Cannot migrate SQLite database: both '{legacy_table}' and "
                f"'{target_table}' tables contain data. Merge them manually "
                "before starting the API."
            )

        for index_name, table, columns in _UNIQUE_INDEXES:
            if table not in existing_tables:
                continue
            columns_sql = ", ".join(_quote(column) for column in columns)
            connection.exec_driver_sql(
                f"CREATE UNIQUE INDEX IF NOT EXISTS {_quote(index_name)} "
                f"ON {_quote(table)} ({columns_sql})"
            )


def ensure_sqlite_columns(engine: Engine) -> None:
    """Adiciona colunas que existem no modelo mas não no banco SQLite."""
    from app.models.book import Book, BookImage
    from app.models.favorite import Favorite
    from app.models.user import User

    models = (User, Book, BookImage, Favorite)

    with engine.begin() as connection:
        inspector = inspect(connection)
        existing_tables = set(inspector.get_table_names())

        for model in models:
            table = model.__tablename__
            if table not in existing_tables:
                continue

            existing_columns = {
                column["name"] for column in inspector.get_columns(table)
            }
            for column in model.__table__.columns:
                if column.name in existing_columns:
                    continue
                column_type = column.type.compile(connection.dialect)
                default_sql = ""
                if column.server_default is not None:
                    default_text = getattr(column.server_default.arg, "text", None)
                    if default_text is not None:
                        default_sql = f" DEFAULT {default_text}"
                not_null_sql = "" if column.nullable else " NOT NULL"
                connection.exec_driver_sql(
                    f"ALTER TABLE {_quote(table)} ADD COLUMN "
                    f"{_quote(column.name)} {column_type}{default_sql}{not_null_sql}"
                )
