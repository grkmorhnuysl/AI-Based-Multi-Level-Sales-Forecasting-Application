"""Provision the dedicated application login after owner-run schema migrations."""

import re

from psycopg import sql

INSERT_AND_READ = (
    "dataset",
    "import_attempt",
    "import_idempotency_key",
    "sale",
    "training_run",
    "model_version",
    "evaluation",
    "forecast_run",
    "forecast_point",
    "iowa_dataset",
    "iowa_sale",
    "iowa_month",
    "iowa_external_snapshot",
    "iowa_model",
    "iowa_forecast",
    "iowa_scenario",
)
LEASE_FIELDS = (
    "status",
    "reason",
    "attempt_id",
    "worker_id",
    "claimed_at",
    "heartbeat_at",
    "lease_expires_at",
    "error_code",
)
UPDATES = {
    "training_run": (*LEASE_FIELDS, "stage", "cohort"),
    "forecast_run": (*LEASE_FIELDS, "provenance"),
    "iowa_dataset": ("statistics",),
    "iowa_model": ("status", "artifact", "artifact_sha256", "error_code"),
}


def _tables(names):
    return sql.SQL(", ").join(sql.Identifier("public", name) for name in names)


def provision(connection, role, password):
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,62}", role) or role.startswith("pg_"):
        raise ValueError("APP_DB_USER must be a dedicated lowercase PostgreSQL role name")
    if not password or password.startswith("replace-with-"):
        raise ValueError("Set a private APP_DB_PASSWORD")

    login = sql.Identifier(role)
    with connection.transaction():
        owner, database = connection.execute("SELECT current_user, current_database()").fetchone()
        if role == owner:
            raise ValueError("Application login must differ from the migration role")
        existing = connection.execute(
            """
            SELECT rolcanlogin AND NOT (
                rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls
                OR EXISTS (SELECT 1 FROM pg_auth_members WHERE member = r.oid)
            )
            FROM pg_roles r WHERE rolname = %s
            """,
            (role,),
        ).fetchone()
        if existing == (False,):
            raise ValueError("Existing application role has incompatible attributes or membership")

        encrypted = connection.pgconn.encrypt_password(
            password.encode(), role.encode(), b"scram-sha-256"
        ).decode()
        if existing:
            connection.execute(
                sql.SQL("ALTER ROLE {} PASSWORD {}").format(login, sql.Literal(encrypted))
            )
        else:
            connection.execute(
                sql.SQL(
                    "CREATE ROLE {} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT "
                    "NOREPLICATION NOBYPASSRLS PASSWORD {}"
                ).format(login, sql.Literal(encrypted))
            )

        unsafe = connection.execute(
            """
            SELECT has_database_privilege(%(role)s, current_database(), 'CREATE')
                OR has_schema_privilege(%(role)s, 'public', 'CREATE')
                OR has_table_privilege(%(role)s, 'public.schema_migration',
                    'SELECT, INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER')
                OR EXISTS (
                    SELECT FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                    WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p') AND (
                        pg_get_userbyid(c.relowner) = %(role)s
                        OR has_table_privilege(%(role)s, c.oid, 'DELETE, TRUNCATE, TRIGGER')
                    )
                )
            """,
            {"role": role},
        ).fetchone()[0]
        if unsafe:
            raise ValueError("Application role already has excessive project database privileges")

        connection.execute(
            sql.SQL("GRANT CONNECT, TEMPORARY ON DATABASE {} TO {}").format(
                sql.Identifier(database), login
            )
        )
        connection.execute(sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(login))
        connection.execute(
            sql.SQL("GRANT SELECT, INSERT ON TABLE {} TO {}").format(
                _tables(INSERT_AND_READ), login
            )
        )
        for table, columns in UPDATES.items():
            connection.execute(
                sql.SQL("GRANT UPDATE ({}) ON TABLE {} TO {}").format(
                    sql.SQL(", ").join(map(sql.Identifier, columns)), _tables((table,)), login
                )
            )
