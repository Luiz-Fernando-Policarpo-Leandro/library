from sqlalchemy import Engine, inspect, text


_LEGACY_TABLES = {
    "usuarios": "Usuario",
    "livros": "Livro",
    "favoritos": "Favorito",
    "imagens_livro": "ImagemLivro",
}

_LEGACY_COLUMNS = {
    "Usuario": {
        "id_usuario": "IDUsuario",
        "nome": "Nome",
        "email": "Email",
        "login": "Login",
        "senha_hash": "SenhaHash",
        "perfil": "Perfil",
        "ativo": "Ativo",
        "criado_em": "CriadoEm",
    },
    "Livro": {
        "id_livro": "IDLivro",
        "nome": "Nome",
        "descricao": "Descricao",
        "disponivel": "Disponivel",
        "id_usuario": "IDUsuario",
        "criado_em": "CriadoEm",
        "atualizado_em": "AtualizadoEm",
    },
    "Favorito": {
        "id_usuario": "IDUsuario",
        "id_livro": "IDLivro",
        "criado_em": "CriadoEm",
    },
    "ImagemLivro": {
        "id_imagem_livro": "IDImagemLivro",
        "id_livro": "IDLivro",
        "caminho": "Caminho",
        "ordem": "Ordem",
    },
}

_IDENTITY_COLUMNS = {
    "Usuario": "IDUsuario",
    "Livro": "IDLivro",
    "ImagemLivro": "IDImagemLivro",
}

_TIMESTAMP_COLUMNS = {
    "Usuario": ("CriadoEm",),
    "Livro": ("CriadoEm", "AtualizadoEm"),
    "Favorito": ("CriadoEm",),
}

_SERVER_DEFAULTS = {
    "Usuario": {"Ativo": "TRUE", "CriadoEm": "CURRENT_TIMESTAMP"},
    "Livro": {
        "Disponivel": "TRUE",
        "CriadoEm": "CURRENT_TIMESTAMP",
        "AtualizadoEm": "CURRENT_TIMESTAMP",
    },
    "Favorito": {"CriadoEm": "CURRENT_TIMESTAMP"},
}

_PRIMARY_KEYS = {
    "Usuario": ("PK_Usuario", ["IDUsuario"]),
    "Livro": ("PK_Livro", ["IDLivro"]),
    "Favorito": ("PK_Favorito", ["IDUsuario", "IDLivro"]),
    "ImagemLivro": ("PK_ImagemLivro", ["IDImagemLivro"]),
}

_UNIQUE_CONSTRAINTS = {
    "Usuario": (
        ("UK_Usuario_Email", ["Email"]),
        ("UK_Usuario_Login", ["Login"]),
    ),
    "ImagemLivro": (("UK_ImagemLivro_Ordem", ["IDLivro", "Ordem"]),),
}

_FOREIGN_KEYS = {
    "Livro": (
        ("FK_Livro_Usuario", ["IDUsuario"], "Usuario", ["IDUsuario"], None),
    ),
    "Favorito": (
        ("FK_Favorito_Usuario", ["IDUsuario"], "Usuario", ["IDUsuario"], None),
        ("FK_Favorito_Livro", ["IDLivro"], "Livro", ["IDLivro"], None),
    ),
    "ImagemLivro": (
        ("FK_ImagemLivro_Livro", ["IDLivro"], "Livro", ["IDLivro"], "CASCADE"),
    ),
}


def _quote(connection, identifier: str) -> str:
    return connection.dialect.identifier_preparer.quote(identifier)


def _rename_tables(connection) -> None:
    tables = set(inspect(connection).get_table_names())
    for old_name, new_name in _LEGACY_TABLES.items():
        if old_name in tables and new_name in tables:
            raise RuntimeError(
                f"Cannot migrate database: both {old_name} and {new_name} tables exist"
            )
        if old_name in tables:
            connection.exec_driver_sql(
                f"ALTER TABLE {_quote(connection, old_name)} "
                f"RENAME TO {_quote(connection, new_name)}"
            )
            tables.remove(old_name)
            tables.add(new_name)


def _rename_columns(connection) -> None:
    tables = set(inspect(connection).get_table_names())
    for table, columns in _LEGACY_COLUMNS.items():
        if table not in tables:
            continue

        existing_columns = {
            column["name"] for column in inspect(connection).get_columns(table)
        }
        for old_name, new_name in columns.items():
            has_old_name = old_name in existing_columns
            has_new_name = new_name in existing_columns

            if has_old_name and has_new_name:
                raise RuntimeError(
                    f"Cannot migrate {table}: both {old_name} and {new_name} columns exist"
                )
            if not has_old_name and not has_new_name:
                raise RuntimeError(
                    f"Cannot migrate {table}: neither {old_name} nor {new_name} column exists"
                )
            if has_old_name:
                connection.exec_driver_sql(
                    f"ALTER TABLE {_quote(connection, table)} RENAME COLUMN "
                    f"{_quote(connection, old_name)} TO {_quote(connection, new_name)}"
                )
                existing_columns.remove(old_name)
                existing_columns.add(new_name)


def _rename_profile_type(connection) -> None:
    enum_names = {enum["name"] for enum in inspect(connection).get_enums()}
    if "perfilusuario" in enum_names and "PerfilUsuario" in enum_names:
        raise RuntimeError(
            "Cannot migrate database: both perfilusuario and PerfilUsuario enum types exist"
        )
    if "perfilusuario" in enum_names:
        connection.exec_driver_sql(
            "ALTER TYPE perfilusuario RENAME TO " + _quote(connection, "PerfilUsuario")
        )


def _migrate_types_and_defaults(connection, tables: set[str]) -> None:
    inspector = inspect(connection)
    for table, id_column in _IDENTITY_COLUMNS.items():
        if table not in tables:
            continue

        identity = connection.execute(
            text(
                """
                SELECT is_identity, identity_generation
                FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = :table
                  AND column_name = :column
                """
            ),
            {"table": table, "column": id_column},
        ).one()
        table_sql = _quote(connection, table)
        column_sql = _quote(connection, id_column)
        if identity.is_identity == "NO":
            connection.exec_driver_sql(
                f"ALTER TABLE {table_sql} ALTER COLUMN {column_sql} DROP DEFAULT"
            )
            connection.exec_driver_sql(
                f"ALTER TABLE {table_sql} ALTER COLUMN {column_sql} "
                "ADD GENERATED ALWAYS AS IDENTITY"
            )
            next_value = connection.exec_driver_sql(
                f"SELECT COALESCE(MAX({column_sql}), 0) + 1 FROM {table_sql}"
            ).scalar_one()
            connection.exec_driver_sql(
                f"ALTER TABLE {table_sql} ALTER COLUMN {column_sql} "
                f"RESTART WITH {int(next_value)}"
            )
        elif identity.identity_generation != "ALWAYS":
            connection.exec_driver_sql(
                f"ALTER TABLE {table_sql} ALTER COLUMN {column_sql} SET GENERATED ALWAYS"
            )

    for table, columns in _TIMESTAMP_COLUMNS.items():
        if table not in tables:
            continue
        for column_name in columns:
            column = next(
                column
                for column in inspector.get_columns(table)
                if column["name"] == column_name
            )
            if not getattr(column["type"], "timezone", False):
                connection.exec_driver_sql(
                    f"ALTER TABLE {_quote(connection, table)} "
                    f"ALTER COLUMN {_quote(connection, column_name)} DROP DEFAULT"
                )
                connection.exec_driver_sql(
                    f"ALTER TABLE {_quote(connection, table)} "
                    f"ALTER COLUMN {_quote(connection, column_name)} "
                    f"TYPE TIMESTAMP WITH TIME ZONE USING "
                    f"{_quote(connection, column_name)} AT TIME ZONE 'UTC'"
                )
                connection.exec_driver_sql(
                    f"ALTER TABLE {_quote(connection, table)} "
                    f"ALTER COLUMN {_quote(connection, column_name)} "
                    "SET DEFAULT CURRENT_TIMESTAMP"
                )

    if "Livro" in tables:
        book_name = next(
            column
            for column in inspect(connection).get_columns("Livro")
            if column["name"] == "Nome"
        )
        if getattr(book_name["type"], "length", None) != 150:
            connection.exec_driver_sql(
                'ALTER TABLE "Livro" ALTER COLUMN "Nome" TYPE VARCHAR(150)'
            )
    if "ImagemLivro" in tables:
        image_path = next(
            column
            for column in inspect(connection).get_columns("ImagemLivro")
            if column["name"] == "Caminho"
        )
        if getattr(image_path["type"], "length", None) is not None:
            connection.exec_driver_sql(
                'ALTER TABLE "ImagemLivro" ALTER COLUMN "Caminho" TYPE TEXT'
            )

    for table, defaults in _SERVER_DEFAULTS.items():
        if table not in tables:
            continue
        columns = {
            column["name"]: column
            for column in inspect(connection).get_columns(table)
        }
        for column_name, default in defaults.items():
            if columns[column_name]["default"] is None:
                connection.exec_driver_sql(
                    f"ALTER TABLE {_quote(connection, table)} "
                    f"ALTER COLUMN {_quote(connection, column_name)} SET DEFAULT {default}"
                )


def _ensure_primary_keys(connection, tables: set[str]) -> None:
    for table, (name, columns) in _PRIMARY_KEYS.items():
        if table not in tables:
            continue
        primary_key = inspect(connection).get_pk_constraint(table)
        if primary_key["constrained_columns"] != columns:
            if primary_key["name"]:
                raise RuntimeError(f"Cannot migrate {table}: unexpected primary key")
            columns_sql = ", ".join(_quote(connection, column) for column in columns)
            connection.exec_driver_sql(
                f"ALTER TABLE {_quote(connection, table)} "
                f"ADD CONSTRAINT {_quote(connection, name)} PRIMARY KEY ({columns_sql})"
            )
        elif primary_key["name"] != name:
            connection.exec_driver_sql(
                f"ALTER TABLE {_quote(connection, table)} "
                f"RENAME CONSTRAINT {_quote(connection, primary_key['name'])} "
                f"TO {_quote(connection, name)}"
            )


def _ensure_unique_constraints(connection, tables: set[str]) -> None:
    for table, constraints in _UNIQUE_CONSTRAINTS.items():
        if table not in tables:
            continue
        for name, columns in constraints:
            inspector = inspect(connection)
            unique_constraint = next(
                (
                    constraint
                    for constraint in inspector.get_unique_constraints(table)
                    if constraint["column_names"] == columns
                ),
                None,
            )
            if unique_constraint:
                if unique_constraint["name"] != name:
                    connection.exec_driver_sql(
                        f"ALTER TABLE {_quote(connection, table)} "
                        f"RENAME CONSTRAINT {_quote(connection, unique_constraint['name'])} "
                        f"TO {_quote(connection, name)}"
                    )
                continue

            unique_index = next(
                (
                    index
                    for index in inspector.get_indexes(table)
                    if index["unique"] and index["column_names"] == columns
                ),
                None,
            )
            if unique_index:
                connection.exec_driver_sql(
                    f"ALTER TABLE {_quote(connection, table)} "
                    f"ADD CONSTRAINT {_quote(connection, name)} UNIQUE USING INDEX "
                    f"{_quote(connection, unique_index['name'])}"
                )
                continue

            columns_sql = ", ".join(_quote(connection, column) for column in columns)
            connection.exec_driver_sql(
                f"ALTER TABLE {_quote(connection, table)} "
                f"ADD CONSTRAINT {_quote(connection, name)} UNIQUE ({columns_sql})"
            )


def _ensure_foreign_keys(connection, tables: set[str]) -> None:
    for table, constraints in _FOREIGN_KEYS.items():
        if table not in tables:
            continue
        for name, columns, referred_table, referred_columns, ondelete in constraints:
            inspector = inspect(connection)
            matching_keys = [
                foreign_key
                for foreign_key in inspector.get_foreign_keys(table)
                if foreign_key["constrained_columns"] == columns
                and foreign_key["referred_table"] == referred_table
                and foreign_key["referred_columns"] == referred_columns
            ]
            if len(matching_keys) == 1 and (
                (matching_keys[0].get("options") or {}).get("ondelete") == ondelete
            ):
                if matching_keys[0]["name"] != name:
                    connection.exec_driver_sql(
                        f"ALTER TABLE {_quote(connection, table)} "
                        f"RENAME CONSTRAINT {_quote(connection, matching_keys[0]['name'])} "
                        f"TO {_quote(connection, name)}"
                    )
                continue

            for foreign_key in matching_keys:
                connection.exec_driver_sql(
                    f"ALTER TABLE {_quote(connection, table)} "
                    f"DROP CONSTRAINT {_quote(connection, foreign_key['name'])}"
                )

            local_columns = ", ".join(_quote(connection, column) for column in columns)
            remote_columns = ", ".join(
                _quote(connection, column) for column in referred_columns
            )
            delete_clause = f" ON DELETE {ondelete}" if ondelete else ""
            connection.exec_driver_sql(
                f"ALTER TABLE {_quote(connection, table)} "
                f"ADD CONSTRAINT {_quote(connection, name)} "
                f"FOREIGN KEY ({local_columns}) "
                f"REFERENCES {_quote(connection, referred_table)} ({remote_columns})"
                f"{delete_clause}"
            )


def migrate_legacy_schema(engine: Engine) -> None:
    with engine.begin() as connection:
        _rename_tables(connection)
        _rename_columns(connection)
        _rename_profile_type(connection)
        tables = set(inspect(connection).get_table_names())
        _migrate_types_and_defaults(connection, tables)
        _ensure_primary_keys(connection, tables)
        _ensure_unique_constraints(connection, tables)
        _ensure_foreign_keys(connection, tables)
