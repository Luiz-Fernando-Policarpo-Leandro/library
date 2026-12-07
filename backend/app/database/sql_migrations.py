from pathlib import Path

from sqlalchemy import Engine, inspect, text


_MIGRATIONS_DIR = (
    Path(__file__).resolve().parents[2] / "database" / "migrations"
)
_INITIAL_SCHEMA_VERSION = "005_create_imagem_livro.sql"
_SCHEMA_COMPATIBILITY_VERSION = "__legacy_schema_compatibility__"
_APPLICATION_TABLES = {
    "Usuario",
    "Livro",
    "Favorito",
    "ImagemLivro",
    "usuarios",
    "livros",
    "favoritos",
    "imagens_livro",
}
_APPLICATION_TYPES = {"PerfilUsuario", "perfilusuario"}


def _has_existing_application_schema(connection) -> bool:
    inspector = inspect(connection)
    existing_tables = set(inspector.get_table_names())
    existing_types = {enum["name"] for enum in inspector.get_enums()}
    return bool(
        existing_tables & _APPLICATION_TABLES
        or existing_types & _APPLICATION_TYPES
    )


def run_sql_migrations(engine: Engine) -> bool:
    """Apply pending SQL files and report whether legacy compatibility is needed."""
    migration_files = sorted(_MIGRATIONS_DIR.glob("*.sql"))
    migration_versions = [migration.name for migration in migration_files]
    if _INITIAL_SCHEMA_VERSION not in migration_versions:
        raise RuntimeError(
            f"Initial database migration not found: {_INITIAL_SCHEMA_VERSION}"
        )

    with engine.begin() as connection:
        connection.exec_driver_sql(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        applied_versions = set(
            connection.execute(
                text("SELECT version FROM schema_migrations")
            ).scalars()
        )
        has_existing_schema = _has_existing_application_schema(connection)
        is_new_schema = not applied_versions and not has_existing_schema

        if not applied_versions:
            if has_existing_schema:
                baseline_versions = [
                    version
                    for version in migration_versions
                    if version <= _INITIAL_SCHEMA_VERSION
                ]
                connection.execute(
                    text(
                        "INSERT INTO schema_migrations (version) "
                        "VALUES (:version)"
                    ),
                    [{"version": version} for version in baseline_versions],
                )
                applied_versions.update(baseline_versions)
                return True

        if (
            has_existing_schema
            and _SCHEMA_COMPATIBILITY_VERSION not in applied_versions
        ):
            return True

        for migration_file in migration_files:
            if migration_file.name in applied_versions:
                continue

            migration_sql = migration_file.read_text(encoding="utf-8").strip()
            if not migration_sql:
                raise RuntimeError(
                    f"Database migration is empty: {migration_file.name}"
                )

            connection.exec_driver_sql(migration_sql)
            connection.execute(
                text(
                    "INSERT INTO schema_migrations (version) "
                    "VALUES (:version)"
                ),
                {"version": migration_file.name},
            )
            applied_versions.add(migration_file.name)

        if is_new_schema:
            connection.execute(
                text(
                    "INSERT INTO schema_migrations (version) "
                    "VALUES (:version)"
                ),
                {"version": _SCHEMA_COMPATIBILITY_VERSION},
            )
            applied_versions.add(_SCHEMA_COMPATIBILITY_VERSION)

        return _SCHEMA_COMPATIBILITY_VERSION not in applied_versions


def mark_schema_compatibility_complete(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO schema_migrations (version) "
                "VALUES (:version) ON CONFLICT (version) DO NOTHING"
            ),
            {"version": _SCHEMA_COMPATIBILITY_VERSION},
        )
