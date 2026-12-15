from datetime import timedelta
from uuid import uuid4

from app.baselines import future_months
from app.run_queue import Queue, claim_next
from app.worker import process_once
from tests.test_monthly_sales import seed


def fixture_data(database, source=None):
    months = future_months("2019-12", 60)
    rows = [(m + "-01", "A", None, "UK", 1, str(v), str(v)) for v, m in enumerate(months, 1)]
    dataset = seed(database, rows, months, source=source)
    return dict(dataset_id=str(dataset), scope="product", entity_id="A")


def test_automl_lifecycle(client, database, connect_to_test_schema, tmp_path, monkeypatch):
    monkeypatch.setenv("MODEL_ARTIFACT_DIR", str(tmp_path))
    query = fixture_data(database)
    api = "/api/v1"
    runs = api + "/training-runs"
    request = dict(**query, experiment_version="1", target="revenue", mode="auto")

    def history():
        response = client.get(api + "/automl", params=query)
        assert response.status_code == 200, response.text
        assert response.json()["profile"]["dataset"]["products_with_price_changes"] == 1
        return response.json()["models"]

    def work():
        assert process_once(connect_to_test_schema, uuid4(), tmp_path)

    assert history() == []
    run = client.post(runs, json=request).json()["id"]
    assert client.post(runs, json=request).json()["id"] == run
    claim = claim_next(database, Queue.TRAINING, uuid4(), timedelta(seconds=10))
    database.execute("UPDATE training_run SET lease_expires_at=now() WHERE id=%s", (claim.run_id,))
    work()
    details = client.get(runs + "/" + run).json()
    assert details["status"] == "Completed", details
    assert details["progress"]["completed"] > 2
    first = details["model_ids"][0]
    report = client.get(f"{api}/models/{first}/evaluation").json()["automl"]
    assert report["origins"] and report["test"] == "no_independent_test"
    assert history()[0]["active"]
    assert database.execute(
        "SELECT count(*) FROM evaluation WHERE model_id=%s", (first,)
    ).fetchone() == (len(report["origins"]),)
    work()
    saved = client.get(api + "/forecast-runs/" + details["forecast_id"]).json()
    assert saved["status"] == "Completed", saved
    assert len(saved["points"]) == 12 and saved["points"][0]["target_month"] == "2025-01-01"
    assert client.post(runs, json=request).json()["id"] == run
    quick = client.post(runs, json=dict(request, mode="quick")).json()["id"]
    work()
    quick_model = client.get(runs + "/" + quick).json()["model_ids"][0]
    comparison = client.get(f"{api}/models/{quick_model}/evaluation").json()["automl"]
    assert report["production"]
    assert comparison["reference"] == report["selected"]
    assert not comparison["production"]
    assert history()[1]["active"]
    work()
    manual = dict(request, mode="manual", algorithm="ses", params={"alpha": 0.5})
    assert client.post(runs, json=manual).status_code == 202
    work()
    second, _, original = history()
    assert second["experimental"] and not second["active"] and original["active"]
    assert client.post(f"{api}/models/{second['id']}/activate").status_code == 200
    assert history()[0]["active"]
    rerun = client.post(runs, json=request).json()["id"]
    assert rerun != run
    policy = database.execute("SELECT split FROM training_run WHERE id=%s", (rerun,)).fetchone()[0]
    assert policy["reference"] == report["selected"]
    assert policy["incumbent"] == second["id"]
    assert client.post(f"{api}/models/{first}/activate").status_code == 200
    file = database.execute(
        "SELECT artifact_path FROM model_version WHERE id=%s", (second["id"],)
    ).fetchone()[0]
    (tmp_path / file).write_text("{}")
    assert client.post(f"{api}/models/{second['id']}/activate").status_code == 409
    assert history()[2]["active"] and not history()[0]["integrity"]
    work()
    assert database.execute(
        "SELECT error_code FROM forecast_run WHERE model_id=%s", (second["id"],)
    ).fetchone() == ("ArtifactIntegrityFailure",)
    work()
    assert client.get(runs + "/" + rerun).json()["status"] == "Completed"
    assert next(model for model in history() if model["active"])["id"] == first
    assert client.post(runs, json=manual).json()["id"] != second["training_run_id"]


def test_closed_source(client, database):
    query = fixture_data(database, {"series_source_id": "uk_mmo"})
    assert client.get("/api/v1/automl", params=query).status_code == 409
