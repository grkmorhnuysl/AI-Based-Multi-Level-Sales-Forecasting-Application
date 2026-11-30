import os
from secrets import token_urlsafe
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql

from app.db_permissions import provision
from app.migrate import migrate


def test_dedicated_runtime_login_on_disposable_database():
    url = os.getenv("TEST_DATABASE_ADMIN_URL")
    if not url:
        pytest.skip(
            "TEST_DATABASE_ADMIN_URL must allow creation of a disposable database and login"
        )
    name = "closure_" + uuid4().hex
    role = name + "_app"
    password = token_urlsafe(32)
    database, login = sql.Identifier(name), sql.Identifier(role)
    with psycopg.connect(url, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(database))
        try:
            with psycopg.connect(url, dbname=name) as owner:
                migrate(owner)
                provision(owner, role, password)
                provision(owner, role, password)
                with pytest.raises(ValueError, match="differ"):
                    provision(owner, owner.info.user, password)
                assert owner.execute(
                    """SELECT NOT (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication
                                      OR rolbypassrls OR rolinherit)
                       FROM pg_roles WHERE rolname = %s""",
                    (role,),
                ).fetchone() == (True,)
            with psycopg.connect(
                url, dbname=name, user=role, password=password, autocommit=True
            ) as app:
                assert app.execute("SELECT current_user").fetchone() == (role,)
                assert app.execute("SELECT count(*) FROM dataset").fetchone() == (0,)
                app.execute("CREATE TEMP TABLE sample_input (n int)")
                with app.cursor().copy("COPY sample_input FROM STDIN") as copy:
                    copy.write_row((7,))
                assert app.execute("SELECT n FROM sample_input").fetchone() == (7,)
                app.execute("UPDATE training_run SET status = 'Pending' WHERE false")
                for statement in (
                    "CREATE TABLE public.app_should_not_create (n int)",
                    "SELECT * FROM schema_migration",
                    "SELECT * FROM dataset_profile",
                    "DELETE FROM sale WHERE false",
                    "TRUNCATE evaluation",
                    "UPDATE training_run SET dataset_id = NULL WHERE false",
                    "UPDATE iowa_model SET version = 'other' WHERE false",
                ):
                    with pytest.raises(psycopg.errors.InsufficientPrivilege):
                        app.execute(statement)
        finally:
            admin.execute(sql.SQL("DROP DATABASE {}").format(database))
            admin.execute(sql.SQL("DROP ROLE IF EXISTS {}").format(login))
