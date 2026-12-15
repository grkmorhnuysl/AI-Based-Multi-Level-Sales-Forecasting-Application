from uuid import uuid4

from app.baselines import future_months
from app.worker import process_once
from tests.test_monthly_sales import seed


def test_monitor_requires_same_history_and_three_measured_months(
    client, database, connect_to_test_schema, tmp_path
):
    months = future_months("2019-12", 28)

    def snapshot(n, source="retail", change=0, skip=()):
        rows = []
        for i, m in enumerate(months[:n]):
            value = str((100 if i < 24 else 200) + (change if i == 0 else 0))
            if i not in skip:
                rows.append((m + "-01", "P1", None, "UK", 1, value, value))
        return seed(
            database,
            rows,
            [m for i, m in enumerate(months[:n]) if i not in skip],
            source={"series_source_id": source},
        )

    old = snapshot(24)
    api = "/api/v1"
    quality = client.get(f"{api}/datasets/{old}/quality").json()
    assert quality["products"] == 1 and quality["missing_customer"] == 100
    body = dict(
        dataset_id=str(old), scope="company", target="revenue", mode="auto", experiment_version="1"
    )
    run = client.post(api + "/training-runs", json=body).json()["id"]
    for _ in range(2):
        assert process_once(connect_to_test_schema, uuid4(), tmp_path)
    forecast = client.get(api + "/training-runs/" + run).json()["forecast_id"]

    def review(key):
        return client.get(f"{api}/forecasts/{forecast}/monitor", params={"dataset_id": key})

    for key in [old, snapshot(28, "other"), snapshot(28, change=1)]:
        assert review(key).status_code == 409
    assert not review(snapshot(26)).json()["retrain"]
    new = snapshot(28, skip=(25,))
    result = review(new).json()
    automatic = client.get(f"{api}/datasets/{new}/quality").json()["monitoring"]
    assert len(automatic) == 1 and automatic[0]["run_id"] == forecast
    assert automatic[0]["retrain"]
    assert result["months"] == 3 and result["retrain"]
    assert result["metrics"]["wape_percent"] == 50
    assert {"kind": "missing_complete_month", "month": months[25]} in result["reviews"]
    assert database.execute("SELECT count(*) FROM training_run").fetchone() == (1,)
