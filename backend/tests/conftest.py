import os
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql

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
