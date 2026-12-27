import hashlib
import json
import logging
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from psycopg.types.json import Jsonb

from app import main
from app.baselines import future_months
from app.forecast_jobs import EXPERIMENT, F09_SELECTION, locked_selection, reconcile_artifacts
from app.run_queue import Queue, claim_next
from app.worker import process_once
from tests.test_monthly_sales import seed


def test_annual_training_and_fiscal_forecast_follow_recent_dataset(
    client, database, connect_to_test_schema, tmp_path
):
    months = future_months("2021-12", 36)
    rows = [(f"{month}-01", "A", None, "UK", 1, "1", "1") for month in months]
    dataset = seed(database, rows, months)
    experiment = client.get("/api/v1/experiments/1", params={"dataset_id": dataset}).json()
    assert experiment["demo_fit"] == {"start": "2023-01", "end": "2024-12"}
    assert experiment["demo_forecast"]["start"] == "2025-12"
    criteria = {
        "dataset_id": str(dataset),
        "scope": "product",
        "target": "revenue",
        "entity_id": "A",
    }
    pending = client.post("/api/v1/training-runs", json={**criteria, "experiment_version": "1"})
    assert pending.status_code == 202, pending.text
    assert process_once(connect_to_test_schema, uuid4(), tmp_path)
    model = client.get(f"/api/v1/training-runs/{pending.json()['id']}").json()["model_ids"][0]
    run = client.post(
        "/api/v1/forecast-runs", json={**criteria, "model_id": model, "fiscal_start": "2025-12-01"}
    )
    assert run.status_code == 202, run.text
    assert process_once(connect_to_test_schema, uuid4(), tmp_path)
    result = client.get(f"/api/v1/forecast-runs/{run.json()['id']}").json()
    assert [result["points"][0]["target_month"], result["points"][-1]["target_month"]] == [
        "2025-12-01",
        "2026-11-01",
    ]


def test_worker_contract_matches_documented_experiment():
    path = Path(__file__).resolve().parents[2] / "docs/contracts/experiment-v1.json"
    assert EXPERIMENT == json.loads(path.read_text(encoding="utf-8"))


def test_f09_selection_requires_matching_dataset_scope_target_and_experiment():
    digest = F09_SELECTION["identity"]["canonical_sha256"]
    for scope in ("country", "product", "customer"):
        result = locked_selection(digest, EXPERIMENT, scope, "revenue")
        assert result["method"] == "seasonal_naive"
        assert result["reason"] == "BaselineRetained"
    assert locked_selection("0" * 64, EXPERIMENT, "country", "revenue") is None
    assert locked_selection(digest, EXPERIMENT, "company", "revenue") is None
    assert locked_selection(digest, EXPERIMENT, "country", "quantity") is None
    assert locked_selection(digest, {**EXPERIMENT, "version": "2"}, "country", "revenue") is None


def test_f09_preserves_each_ledger_and_its_validation_results():
    from app.forecast_jobs import F09_RECORDS

    assert len(F09_RECORDS) == 2
    for digest, (selection, evaluation) in F09_RECORDS.items():
        assert (
            locked_selection(digest, EXPERIMENT, "country", "revenue")
            == selection["scopes"]["country"]
        )
        for result in evaluation.values():
            assert result["validation"]["source_sha256"] == selection["validation_sha256"]
        expected = 6319.21 if selection is F09_SELECTION else 9572.32
        metrics = evaluation["country"]["validation"]["metrics"]["seasonal_naive"]
        assert round(metrics["mae_gbp"], 2) == expected


def test_company_training_forecast_and_model_integrity(
    client, database, connect_to_test_schema, tmp_path, monkeypatch, caplog
):
    monkeypatch.setattr(logging.getLogger("app"), "propagate", True)
    caplog.set_level(logging.INFO, logger="app")
    months = future_months("2009-11", 25)
    calendar = {"complete_months": months[:-1], "partial_months": months[-1:], "unknown_months": []}
    csv_lines = [
        "sale_date,invoice_no,product_id,customer_id,country,quantity,unit_price,"
        "revenue,source_sheet,source_row,description"
    ]
    for index, month in enumerate(months, start=2):
        csv_lines.append(
            f"{month}-01,I{index},P1,PRIVATE-CUSTOMER,,1,{index},{index},"
            f"Test,{index},PRIVATE-FILE-CONTENT"
        )
    raw = ("\n".join(csv_lines) + "\n").encode()
    metadata = {
        "schema_version": "1",
        "policy_version": "positive-sales-gbp-v1",
        "canonical_sha256": hashlib.sha256(raw).hexdigest(),
        "currency": "GBP",
        "date_convention": "source-local-calendar-date",
        "source": {"kind": "synthetic"},
        "coverage": calendar,
    }
    imported = client.post(
        "/api/v1/datasets/import",
        files={"file": ("sales.csv", raw, "text/csv")},
        data={"metadata": json.dumps(metadata)},
    )
    assert imported.status_code == 201
    payload = {"dataset_id": imported.json()["dataset_id"], "scope": "company", "target": "revenue"}
    training = client.post("/api/v1/training-runs", json={**payload, "experiment_version": "1"})
    assert training.status_code == 202
    assert training.json()["status"] == "Pending"
    train_path = f"/api/v1/training-runs/{training.json()['id']}"
    assert client.get(train_path).json()["status"] == "Pending"
    worker = uuid4()
    assert process_once(connect_to_test_schema, worker, tmp_path)
    completed = client.get(train_path).json()
    assert completed["status"] == "Completed", completed
    model = completed["model_ids"][0]
    evaluation = client.get(f"/api/v1/models/{model}/evaluation")
    assert evaluation.status_code == 200
    result = evaluation.json()
    assert set(result["evaluations"][0]["metrics"]) == {"naive", "seasonal_naive"}
    assert [row["partition"] for row in result["evaluations"]] == ["validation"]
    assert result["pooled"] is None
    assert client.get(f"/api/v1/models/{uuid4()}/evaluation").status_code == 404
    date, filename, predictions = database.execute(
        "SELECT fit_end, artifact_path, predictions_path FROM model_version JOIN evaluation "
        "ON evaluation.model_id = model_version.id"
    ).fetchone()
    assert date.isoformat() == "2011-11-01"
    assert len(json.loads((tmp_path / predictions).read_text())["results"]) == 2
    reconcile_artifacts(database, tmp_path)
    assert (tmp_path / predictions).exists()

    request = {**payload, "model_id": model, "fiscal_start": "2012-12-01"}
    for invalid_date in ("2010-12-01", "2011-11-01", "2021-12-01"):
        invalid = client.post(
            "/api/v1/forecast-runs", json={**request, "fiscal_start": invalid_date}
        )
        assert invalid.status_code == 400
        assert invalid.json()["error"]["code"] == "InvalidFiscalStart"
    created = client.post("/api/v1/forecast-runs", json=request)
    assert created.status_code == 202
    path = f"/api/v1/forecast-runs/{created.json()['id']}"
    assert client.get(path).json()["points"] is None
    assert process_once(connect_to_test_schema, worker, tmp_path)
    result = client.get(path).json()
    assert result["status"] == "Completed", result
    assert result["total_horizon"] == 24
    assert len(result["provenance"]["artifact_sha256"]) == 64
    assert len(result["points"]) == result["returned_horizon"] == 12
    assert result["points"][0]["target_month"] == "2012-12-01"
    assert result["points"][-1]["target_month"] == "2013-11-01"

    dead_connection = connect_to_test_schema()
    with dead_connection:
        pid = dead_connection.info.backend_pid
        assert database.execute("SELECT pg_terminate_backend(%s)", (pid,)).fetchone()[0]
        with monkeypatch.context() as patch:
            patch.setattr(main, "open_database", lambda: dead_connection)
            unavailable = client.get(path, headers={"X-Request-ID": "f11-db-interrupted"})
            assert unavailable.status_code == 503
            assert unavailable.json()["request_id"] == "f11-db-interrupted"
    assert client.get(path).json() == result

    with TestClient(main.app) as other:
        credentials = {"email": "second@example.org", "password": "private-test"}
        assert other.post("/api/v1/auth/register", json=credentials).is_success
        for url in (path, train_path, f"/api/v1/models/{model}/evaluation"):
            assert other.get(url).status_code == 404
        assert other.get("/api/v1/forecast-runs").json()["items"] == []
        assert other.post("/api/v1/forecast-runs", json=request).status_code == 404
        assert other.post(f"/api/v1/models/{model}/activate").status_code == 404
        assert client.get(path).json() == result

    missing = client.post("/api/v1/forecast-runs", json=request)
    assert missing.status_code == 202
    artifact = tmp_path / filename
    parked = artifact.with_suffix(".parked")
    artifact.rename(parked)
    try:
        assert process_once(connect_to_test_schema, worker, tmp_path)
        missing_run = client.get(f"/api/v1/forecast-runs/{missing.json()['id']}").json()
        assert missing_run["status"] == "Failed"
        assert missing_run["error_code"] == "ArtifactIntegrityFailure"
        assert missing_run["points"] is None
    finally:
        parked.rename(artifact)
    assert client.get(path).json() == result

    (tmp_path / filename).write_text("tampered", encoding="utf-8")
    retry = client.post("/api/v1/forecast-runs", json=request)
    assert retry.status_code == 202
    assert process_once(connect_to_test_schema, worker, tmp_path)
    failed = client.get(f"/api/v1/forecast-runs/{retry.json()['id']}").json()
    assert failed["status"] == "Failed"
    assert failed["error_code"] == "ArtifactIntegrityFailure"
    assert failed["points"] is None

    interrupted = client.post("/api/v1/training-runs", json={**payload, "experiment_version": "1"})
    assert interrupted.status_code == 202
    attempt = claim_next(database, Queue.TRAINING, uuid4(), timedelta(minutes=1))
    orphan = tmp_path / f"{attempt.attempt_id}.json"
    orphan.write_text("unpublished artifact", encoding="utf-8")
    staged = tmp_path / f".{attempt.attempt_id}.model.tmp"
    staged.write_text("interrupted write", encoding="utf-8")
    reconcile_artifacts(database, tmp_path)
    assert orphan.exists()
    database.execute(
        "UPDATE training_run SET lease_expires_at = clock_timestamp() WHERE id = %s",
        (attempt.run_id,),
    )
    assert not process_once(connect_to_test_schema, worker, tmp_path)
    reconcile_artifacts(database, tmp_path)
    assert not orphan.exists()
    assert not staged.exists()
    assert (tmp_path / filename).exists()
    recovered = client.get(f"/api/v1/training-runs/{attempt.run_id}").json()
    assert recovered["status"] == "Failed"
    assert recovered["error_code"] == "LeaseExpired"
    assert recovered["model_ids"] == []
    entries = [record.context for record in caplog.records if hasattr(record, "context")]
    assert any(
        entry.get("request_id") == "f11-db-interrupted" and entry.get("status") == 503
        for entry in entries
    )
    assert any(
        entry.get("run_id") == missing.json()["id"]
        and entry.get("code") == "ArtifactIntegrityFailure"
        for entry in entries
    )
    assert "PRIVATE-CUSTOMER" not in repr(entries)
    assert "PRIVATE-FILE-CONTENT" not in repr(entries)
    assert "PRIVATE-CUSTOMER" not in caplog.text
    assert "PRIVATE-FILE-CONTENT" not in caplog.text


def seed_series(database, rows, complete, partial=(), canonical_sha256=None):
    dataset_id = database.execute(
        """
        INSERT INTO dataset (
            canonical_sha256, schema_version, policy_version, currency,
            date_convention, source, coverage
        ) VALUES (%s, '1', 'positive-sales-gbp-v1', 'GBP', 'source-local-calendar-date', '{}', %s)
        RETURNING id
        """,
        (
            canonical_sha256 or uuid4().hex * 2,
            Jsonb(
                {
                    "complete_months": complete,
                    "partial_months": partial,
                    "unknown_months": [],
                }
            ),
        ),
    ).fetchone()[0]
    with database.cursor() as cursor:
        cursor.executemany(
            """
            INSERT INTO sale (
                dataset_id, sale_date, invoice_no, product_id, customer_id, country,
                quantity, unit_price, revenue, source_sheet, source_row
            ) VALUES (%s, %s, 'I1', %s, %s, %s, %s, %s, %s, 'Fixture', %s)
            """,
            [(dataset_id, *row, number) for number, row in enumerate(rows, start=2)],
        )
    return dataset_id


def test_experimental_median_is_opt_in_and_hash_scoped(
    client, database, connect_to_test_schema, tmp_path
):
    months = future_months("2009-11", 24)
    rows = [
        (month + "-01", "001", "C1", "UK", 1, str(100 + index), str(100 + index))
        for index, month in enumerate(months)
    ]
    dataset = seed_series(database, rows, months)
    payload = {
        "dataset_id": str(dataset),
        "scope": "product",
        "target": "revenue",
        "entity_id": "001",
    }
    training = {**payload, "experiment_version": "1", "method": "median_12"}
    rejected = client.post("/api/v1/training-runs", json=training)
    assert rejected.status_code == 422
    assert rejected.json()["error"]["code"] == "ExperimentalMethodUnavailable"

    digest = F09_SELECTION["identity"]["canonical_sha256"]
    allowed = seed_series(database, rows, months, canonical_sha256=digest)
    trial = client.post("/api/v1/training-runs", json={**training, "dataset_id": str(allowed)})
    assert trial.status_code == 202, trial.json()
    assert process_once(connect_to_test_schema, uuid4(), tmp_path)
    run = client.get(f"/api/v1/training-runs/{trial.json()['id']}").json()
    assert run["status"] == "Completed"
    model_id = run["model_ids"][0]
    report = client.get(f"/api/v1/models/{model_id}/evaluation").json()
    assert report["algorithm"] == "median_12"
    assert report["selection_reason"] == "historical_median_preview"
    assert report["pooled"] is None
    assert "median_12" in report["evaluations"][0]["metrics"]

    created = client.post(
        "/api/v1/forecast-runs",
        json={
            **payload,
            "dataset_id": str(allowed),
            "model_id": model_id,
            "fiscal_start": "2011-12-01",
        },
    )
    assert created.status_code == 202, created.json()
    assert process_once(connect_to_test_schema, uuid4(), tmp_path)
    saved = client.get(f"/api/v1/forecast-runs/{created.json()['id']}").json()
    assert saved["status"] == "Completed"
    assert saved["provenance"]["algorithm"] == "median_12"
    assert [point["value"] for point in saved["points"]] == ["117.5000"] * 12


@pytest.mark.parametrize("use_f09_lock", [False, True])
def test_named_scope_training_and_model_compatibility(
    client, database, connect_to_test_schema, tmp_path, use_f09_lock
):
    months = future_months("2009-11", 24)
    rows = [
        (month + "-01", "001", "C1", "UK", 1, str(100 + index % 12), str(100 + index % 12))
        for index, month in enumerate(months)
    ] + [("2009-12-01", "sparse", "sparse", "Sparse", 1, "7", "7")]
    digest = F09_SELECTION["identity"]["canonical_sha256"] if use_f09_lock else None
    dataset = seed_series(database, rows, months, canonical_sha256=digest)
    worker_id = uuid4()
    for scope, entity in (("country", "UK"), ("product", "001"), ("customer", "C1")):
        base = {"dataset_id": str(dataset), "scope": scope, "target": "revenue"}
        missing = client.post("/api/v1/training-runs", json={**base, "experiment_version": "1"})
        assert missing.status_code == 400
        unknown = client.post(
            "/api/v1/training-runs",
            json={
                **base,
                "experiment_version": "1",
                "entity_id": "missing",
            },
        )
        assert unknown.json()["error"]["code"] == "UnknownEntity"
        sparse = {"country": "Sparse", "product": "sparse", "customer": "sparse"}[scope]
        ineligible = client.post(
            "/api/v1/training-runs",
            json={
                **base,
                "experiment_version": "1",
                "entity_id": sparse,
            },
        )
        assert ineligible.status_code == 422
        assert ineligible.json()["error"]["code"] == "InsufficientHistory"
        created = client.post(
            "/api/v1/training-runs",
            json={
                **base,
                "experiment_version": "1",
                "entity_id": entity,
            },
        )
        assert created.status_code == 202, created.json()
        assert process_once(connect_to_test_schema, worker_id, tmp_path)
        run = client.get(f"/api/v1/training-runs/{created.json()['id']}").json()
        assert run["status"] == "Completed", run
        assert run["entity_id"] == entity
        start, end, reason, predictions = database.execute(
            """
            SELECT fit_start, fit_end, selection_reason, predictions_path
            FROM model_version JOIN evaluation ON model_version.id = evaluation.model_id
            WHERE model_version.id = %s
            """,
            (run["model_ids"][0],),
        ).fetchone()
        assert (start.isoformat(), end.isoformat()) == ("2009-12-01", "2011-11-01")
        assert reason == ("BaselineRetained" if use_f09_lock else "validation_mae")
        report = json.loads((tmp_path / predictions).read_text(encoding="utf-8"))
        response = client.get(f"/api/v1/models/{run['model_ids'][0]}/evaluation")
        assert response.status_code == 200
        evaluation = response.json()
        assert evaluation["entity_id"] == entity
        if use_f09_lock:
            pooled = evaluation["pooled"]
            assert pooled["cutoff"] == "2010-11"
            assert pooled["partitions"]["test"]["cohort_size"] > 0
            assert set(pooled["partitions"]["test"]["metrics"]) == {"seasonal_naive"}
            assert pooled["partitions"]["test"]["metrics"]["seasonal_naive"]["mape_reason"] == (
                "ZeroActual"
            )
            assert (
                report["pooled_selection"]["validation_sha256"]
                == (F09_SELECTION["validation_sha256"])
            )
        else:
            assert "pooled_selection" not in report
            assert evaluation["pooled"] is None
        forecast = {
            **base,
            "entity_id": entity,
            "model_id": run["model_ids"][0],
            "fiscal_start": "2011-12-01",
        }
        for change in ({"target": "quantity"}, {"entity_id": sparse}, {"dataset_id": str(uuid4())}):
            invalid = client.post("/api/v1/forecast-runs", json={**forecast, **change})
            assert invalid.status_code == 409
            assert invalid.json()["error"]["code"] == "IncompatibleModel"
        unknown_forecast = client.post(
            "/api/v1/forecast-runs", json={**forecast, "entity_id": "missing"}
        )
        assert unknown_forecast.status_code == 404
        assert unknown_forecast.json()["error"]["code"] == "UnknownEntity"
        accepted = client.post("/api/v1/forecast-runs", json=forecast)
        assert accepted.status_code == 202, accepted.json()
        assert process_once(connect_to_test_schema, worker_id, tmp_path)
        result = client.get(f"/api/v1/forecast-runs/{accepted.json()['id']}").json()
        assert (result["status"], result["scope"], result["entity_id"]) == (
            "Completed",
            scope,
            entity,
        )
        assert [point["value"] for point in result["points"]] == [
            f"{amount}.0000" for amount in range(100, 112)
        ]

    listing = client.get("/api/v1/forecast-runs", params={"dataset_id": str(dataset), "limit": 1})
    assert listing.status_code == 200
    assert listing.json()["total"] == 3
    assert listing.json()["items"][0]["scope"] == "customer"
    next_page = client.get(
        "/api/v1/forecast-runs", params={"dataset_id": str(dataset), "limit": 1, "offset": 1}
    )
    assert next_page.json()["items"][0]["scope"] == "product"
    empty = client.get("/api/v1/forecast-runs", params={"target": "quantity"})
    assert empty.json()["items"] == [] and empty.json()["total"] == 0
