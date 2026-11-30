"""Apply pending PostgreSQL migrations with a transaction-scoped lock."""

from importlib.resources import files

import psycopg

from app.config import Settings, runtime_credentials
from app.db_permissions import provision

MIGRATION_LOCK = 453100120101


def migrate(connection: psycopg.Connection) -> list[str]:
    directory = files("app").joinpath("migrations")
    migrations = sorted(
        (file for file in directory.iterdir() if file.name.endswith(".sql")),
        key=lambda file: file.name,
    )
    applied_now = []
    with connection.transaction():
        connection.execute("SELECT pg_advisory_xact_lock(%s)", (MIGRATION_LOCK,))
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migration (
                name text PRIMARY KEY,
                applied_at timestamptz NOT NULL DEFAULT now()
            )
            """
        )
        applied = {row[0] for row in connection.execute("SELECT name FROM schema_migration")}
        for migration in migrations:
            if migration.name in applied:
                continue
            connection.execute(migration.read_text(encoding="utf-8-sig"))
            connection.execute("INSERT INTO schema_migration (name) VALUES (%s)", (migration.name,))
            applied_now.append(migration.name)
    return applied_now


def main() -> None:
    settings = Settings.from_environment(for_migration=True)
    with psycopg.connect(
        host=settings.db_host,
        port=settings.db_port,
        dbname=settings.db_name,
        user=settings.db_user,
        password=settings.db_password,
        connect_timeout=5,
    ) as connection:
        for name in migrate(connection):
            print(f"Applied {name}")
        if (runtime := runtime_credentials()) is not None:
            connection.execute("SELECT pg_advisory_xact_lock(%s)", (MIGRATION_LOCK,))
            provision(connection, *runtime)
            print("Configured application database role")


if __name__ == "__main__":
    main()
