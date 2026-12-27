import os
from contextlib import closing
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql

from app import accounts, main
from app.migrate import migrate

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")


@pytest.fixture
def database():
    if not TEST_DATABASE_URL:
        pytest.skip("TEST_DATABASE_URL is required")
    with psycopg.connect(TEST_DATABASE_URL, connect_timeout=5, autocommit=True) as connection:
        name = f"test_{uuid4().hex}"
        schema = sql.Identifier(name)
        connection.execute(sql.SQL("CREATE SCHEMA {}").format(schema))
        connection.execute(sql.SQL("SET search_path TO {}").format(schema))
        try:
            yield connection
        finally:
            connection.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(schema))


@pytest.fixture
def connect_to_test_schema(database):
    schema = database.execute("SELECT current_schema()").fetchone()[0]

    def connect():
        return psycopg.connect(
            TEST_DATABASE_URL, options=f"-c search_path={schema}", connect_timeout=5
        )

    return connect


@pytest.fixture
def client(database, connect_to_test_schema, monkeypatch, tmp_path):
    monkeypatch.setenv("ACCOUNT_DB", str(tmp_path / "accounts.db"))
    migrate(database)
    monkeypatch.setattr(main, "connect_database", connect_to_test_schema)
    with TestClient(main.app) as client:
        login = {"email": "analist@example.com", "password": "Demo2026!"}
        assert client.post("/api/v1/auth/login", json=login).is_success
        # Direct database fixtures represent data owned by the signed-in account.
        with closing(accounts.database()) as db:
            owner = db.execute(
                "SELECT id FROM workspaces WHERE email=?", (login["email"],)
            ).fetchone()
        database.execute("SELECT set_config('sales.owner', %s, false)", owner)
        yield client
