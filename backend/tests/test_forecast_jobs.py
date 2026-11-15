import hashlib
import json
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

from app.baselines import future_months
from app.forecast_jobs import EXPERIMENT, reconcile_artifacts
from app.run_queue import Queue, claim_next
from app.worker import process_once


def test_worker_contract_matches_documented_experiment():
    path = Path(__file__).resolve().parents[2] / "docs/contracts/experiment-v1.json"
    assert EXPERIMENT == json.loads(path.read_text(encoding="utf-8"))


def test_company_training_forecast_and_model_integrity(
    client, database, connect_to_test_schema, tmp_path
):
    months = future_months("2009-11", 25)
    calendar = {"complete_months": months[:-1], "partial_months": months[-1:], "unknown_months": []}
    csv_lines = [
        "sale_date,invoice_no,product_id,customer_id,country,quantity,unit_price,"
        "revenue,source_sheet,source_row,description"
    ]
    for index, month in enumerate(months, start=2):
        csv_lines.append(f"{month}-01,I{index},P1,,,1,{index},{index},Test,{index},")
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
