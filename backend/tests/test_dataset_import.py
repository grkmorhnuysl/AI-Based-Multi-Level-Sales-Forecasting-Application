import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import dataset_import, main
from app.migrate import migrate

FIXTURES = Path(__file__).resolve().parents[2] / "data" / "fixtures"
VALID = (FIXTURES / "valid_small.csv").read_bytes()
INVALID = (FIXTURES / "invalid_date.csv").read_bytes()


@pytest.fixture
def client(database, connect_to_test_schema, monkeypatch):
    migrate(database)
    monkeypatch.setattr(main, "open_database", connect_to_test_schema)
    with TestClient(main.app) as client:
        yield client


def submit(client, raw, mutate=None):
    metadata = json.loads((FIXTURES / "valid_small.metadata.json").read_text(encoding="utf-8"))
    metadata["canonical_sha256"] = hashlib.sha256(raw).hexdigest()
    if mutate:
        mutate(metadata)
    return client.post(
        "/api/v1/datasets/import",
        files={"file": ("sales.csv", raw, "text/csv")},
        data={"metadata": json.dumps(metadata)},
    )


def counts(database):
    return database.execute(
        "SELECT (SELECT count(*) FROM dataset), (SELECT count(*) FROM sale)"
    ).fetchone()


def test_successful_import_and_replay(client, database):
    response = submit(client, VALID)
    assert response.status_code == 201
    body = response.json()
    assert body["committed_count"] == body["valid_count"] == body["total_count"] > 0
    assert counts(database) == (1, body["committed_count"])
    assert client.get(f"/api/v1/imports/{body['id']}").json() == body

    sale_rows = database.execute(
        "SELECT source_row, product_id, customer_id, country, revenue FROM sale ORDER BY source_row"
    ).fetchall()
    assert sale_rows == [
        (2, "0001", "SYN-C01", "United Kingdom", Decimal("7.0000")),
        (3, "0002", None, None, Decimal("2.2500")),
        (4, "0001", "SYN-C01", "United Kingdom", Decimal("7.0000")),
    ]

    duplicate = submit(client, VALID)
    assert duplicate.status_code == 409
    error = duplicate.json()["error"]
    assert error["code"] == "DuplicateImport"
    assert error["details"]["dataset_id"] == body["dataset_id"]
    assert error["details"]["committed_count"] == 0
    assert counts(database) == (1, body["committed_count"])

    distinct = submit(client, VALID.replace(b"0001", b"0002"))
    assert distinct.status_code == 201
    assert distinct.json()["dataset_id"] != body["dataset_id"]
    assert counts(database) == (2, body["committed_count"] * 2)


def test_rejects_invalid_rows_and_preserves_attempt(client, database):
    response = submit(client, INVALID)
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "ValidationFailure"
    body = error["details"]
    assert body["valid_count"] > 0
    assert body["invalid_count"] == 1
    assert body["committed_count"] == 0
    assert body["dataset_id"] is None
    assert body["issues"][0]["row"] == 3
    assert body["issues"][0]["field"] == "sale_date"
    assert client.get(f"/api/v1/imports/{body['id']}").json() == body
    assert counts(database) == (0, 0)


def test_bad_metadata_is_rejected_before_snapshot(client, database):
    response = submit(client, VALID, lambda metadata: metadata.update(canonical_sha256="0" * 64))
    assert response.status_code == 422
    body = response.json()["error"]["details"]
    assert body["issues"][0]["field"] == "metadata.canonical_sha256"
    assert counts(database) == (0, 0)


def test_concurrent_replay_creates_one_snapshot(client, database):
    with ThreadPoolExecutor(max_workers=2) as executor:
        responses = list(executor.map(lambda _: submit(client, VALID), range(2)))
    assert sorted(response.status_code for response in responses) == [201, 409]
    created = next(response.json() for response in responses if response.status_code == 201)
    assert counts(database) == (1, created["committed_count"])


def test_storage_error_rolls_back_snapshot_and_keeps_attempt(client, database):
    database.execute(
        """
        CREATE FUNCTION reject_one_sale() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            IF NEW.source_row = 3 THEN
                RAISE EXCEPTION 'injected write failure' USING ERRCODE = '23514';
            END IF;
            RETURN NEW;
        END;
        $$;
        CREATE TRIGGER reject_one_sale BEFORE INSERT ON sale
            FOR EACH ROW EXECUTE FUNCTION reject_one_sale();
        """
    )
    response = submit(client, VALID)
    assert response.status_code == 503
    error = response.json()["error"]
    assert error["code"] == "StorageFailure"
    body = error["details"]
    assert body["valid_count"] > 1
    assert body["committed_count"] == 0
    assert body["dataset_id"] is None
    assert client.get(f"/api/v1/imports/{body['id']}").json() == body
    assert counts(database) == (0, 0)


def test_oversized_csv_has_a_persisted_validation_failure(client, database, monkeypatch):
    monkeypatch.setattr(main, "MAX_CSV_BYTES", 8)
    monkeypatch.setattr(dataset_import, "MAX_CSV_BYTES", 8)
    response = submit(client, VALID)
    assert response.status_code == 422
    body = response.json()["error"]["details"]
    assert body["issues"][0]["code"] == "FileTooLarge"
    assert client.get(f"/api/v1/imports/{body['id']}").json() == body
    assert counts(database) == (0, 0)
