"""Test the optional profile across ZIP/COPY, PostgreSQL, the worker and API."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import date
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile
from zlib import error as DeflateError

import pytest
from psycopg import OperationalError

from app import iowa_import, main
from app.config import Settings
from app.iowa_import import REQUIRED
from app.iowa_models import actuals, eligible, history, research, shift
from app.iowa_service import process_once


@pytest.fixture
def enabled(client, monkeypatch):
    monkeypatch.setattr(main, "settings", replace(main.settings, iowa_enabled=True))
    return client


def sales(months, start=date(2019, 1, 1)):
    rows = [",".join(REQUIRED)]
    for index in range(months):
        month = shift(start, index)
        for store, county in (("0010", "19113"), ("0020", "19153")):
            rows.append(f"INV-{store}-{index},{month},{county},0007,{store},2,{100 + index % 12}")
    return ("\n".join(rows) + "\n").encode()


def upload(client, data, check=None):
    return client.post(
        "/api/v1/iowa/datasets/import",
        content=data,
        params={
            "name": "Iowa fixture",
            "version": "test",
            "sha256": check or sha256(data).hexdigest(),
        },
    )


def archive(filename, data):
    stream = BytesIO()
    with ZipFile(stream, "w") as bundle:
        bundle.writestr(filename, data)
    return stream.getvalue()


def enqueue(client, dataset, scope, origin="2024-01-01", method="seasonal_naive"):
    result = client.post(
        "/api/v1/iowa/training-runs",
        json={
            "dataset_id": dataset,
            "scope": scope,
            "origin": origin,
            "method": method,
        },
    )
    assert result.status_code == 202, result.json()
    return result.json()["id"]


def test_option_is_disabled_and_legacy_api_remains_available(client, monkeypatch):
    monkeypatch.delenv("ENABLE_IOWA", raising=False)
    assert not Settings.from_environment().iowa_enabled
    monkeypatch.setattr(main, "settings", replace(main.settings, iowa_enabled=False))
    assert client.get("/api/v1/iowa/datasets").status_code == 404
    profiles = client.get("/api/v1/dataset-profiles").json()["items"]
    assert [item["currency"] for item in profiles] == ["GBP"]
    assert client.get("/api/v1/health/ready").status_code == 200


@pytest.mark.parametrize(
    "name,error",
    [
        ("zip_member", "IowaZipMember"),
        ("truncated", "IowaUnreadableFile"),
        ("quarantine", "IowaQuarantinedMonth"),
        ("conflict", "IowaConflictingIdentity"),
        ("invalid_csv", "IowaCsvRow"),
        ("bad_hash", "IowaHashMismatch"),
    ],
)
def test_invalid_inputs_fail_atomically(enabled, database, name, error):
    good = sales(12)
    bad = {
        "zip_member": archive("../unauthorized.csv", good),
        "truncated": archive("source.csv", good)[:-20],
        "quarantine": sales(1, date(2025, 9, 1)),
        "conflict": good + good.splitlines()[1].replace(b",100", b",101") + b"\n",
        "invalid_csv": good.replace(b"2019-01-01", b"2019-01-71", 1),
        "bad_hash": good,
    }[name]
    response = upload(enabled, bad, "a" * 64 if name == "bad_hash" else None)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == error
    assert database.execute("SELECT count(*) FROM iowa_dataset").fetchone() == (0,)
    assert database.execute("SELECT count(*) FROM iowa_sale").fetchone() == (0,)


@pytest.mark.parametrize("exception", [DeflateError, EOFError])
def test_iowa_unreadable_stream_returns_stable_validation_error(
    enabled, database, monkeypatch, exception
):
    def unreadable(_file):
        raise exception("diagnostic-only message")

    monkeypatch.setattr(iowa_import, "csv_streams", unreadable)
    response = upload(enabled, sales(1))
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "IowaUnreadableFile"
    assert "diagnostic-only message" not in response.text
    assert database.execute("SELECT count(*) FROM iowa_dataset").fetchone() == (0,)
    assert database.execute("SELECT count(*) FROM iowa_sale").fetchone() == (0,)


def test_iowa_database_outage_uses_sanitized_contract(enabled, monkeypatch):
    def unavailable():
        raise OperationalError("diagnostic-only message")

    monkeypatch.setattr(main, "open_database", unavailable)
    for response in (enabled.get("/api/v1/iowa/datasets"), upload(enabled, sales(1))):
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "StorageFailure"
        assert "diagnostic-only message" not in response.text


def test_iowa_api_workflow_preserves_cohorts_forecasts_and_scenarios(
    enabled, connect_to_test_schema
):
    raw = sales(72)
    raw += raw.splitlines()[1] + b"\n"
    data = archive("orders.csv", raw)
    receipt = upload(enabled, data)
    assert receipt.status_code == 201, receipt.json()
    imported = receipt.json()
    dataset = imported["id"]
    assert imported["statistics"]["exact_duplicates"] == 1
    assert imported["statistics"]["accepted_rows"] == 144
    assert upload(enabled, data).status_code == 409
    assert [row["currency"] for row in enabled.get("/api/v1/dataset-profiles").json()["items"]] == [
        "GBP",
        "USD",
    ]

    path = f"/api/v1/iowa/datasets/{dataset}"
    assert enabled.get(path + "/entities", params={"scope": "region"}).json()["items"] == [
        "19113",
        "19153",
    ]
    history_result = enabled.get(
        path + "/history",
        params={
            "scope": "product",
            "entity": "0007",
            "start": "2024-01-01",
            "end": "2024-12-01",
        },
    ).json()
    assert history_result["currency"] == "USD"
    assert history_result["items"][0]["revenue"] == 200

    for scope, entity in (
        ("company", None),
        ("region", "19113"),
        ("product", "0007"),
        ("customer", "0010"),
    ):
        key = enqueue(enabled, dataset, scope, "2025-01-01")
        assert enqueue(enabled, dataset, scope, "2025-01-01") == key
        assert process_once(connect_to_test_schema)
        model = enabled.get(f"/api/v1/iowa/training-runs/{key}").json()
        assert model["status"] == "Completed"
        metadata = model["provenance"]
        assert metadata["metrics"]["origins"] == ["2023-01-01", "2022-01-01"]
        assert metadata["interval_status"] == "development_calibrated"
        assert model["dataset_sha256"] == imported["sha256"]
        parameters = {"model_id": key, "entity": entity, "horizon": 8}
        forecast = enabled.post("/api/v1/iowa/forecast-runs", json=parameters).json()
        assert forecast["scope"] == scope and forecast["currency"] == "USD"
        assert forecast["points"][-1]["month"] == "2025-08-01"
        assert len(forecast["points"]) == 8
        assert set(forecast["points"][0]["intervals"]) == {"0.8", "0.95"}
        assert (
            enabled.post("/api/v1/iowa/forecast-runs", json=parameters).json()["id"]
            == forecast["id"]
        )
        original_path = f"/api/v1/iowa/forecast-runs/{forecast['id']}"
        result = enabled.post(
            original_path + "/scenarios",
            json={
                "kind": "custom",
                "quantity_change": 0.20,
                "county_fips": ["19113"],
                "steps": [1],
            },
        ).json()
        assert result["assumptions"]["classification"] == "conditional_assumptions"
        assert result["points"][1]["revenue"] == forecast["points"][1]["revenue"]
        fraction = 0.5 if scope in ("company", "product") else 1
        assert result["points"][0]["revenue"] == pytest.approx(
            forecast["points"][0]["revenue"] * (1 + fraction * 0.2)
        )
        assert enabled.get(original_path).json()["points"] == forecast["points"]
        assert enabled.get(original_path + "/scenarios").json()["items"][0]["id"] == result["id"]


def test_worker_single_claim_and_recovery_from_processing(enabled, connect_to_test_schema):
    dataset = upload(enabled, sales(60)).json()["id"]
    candidate = enqueue(enabled, dataset, "company")
    with connect_to_test_schema() as connection:
        connection.execute("UPDATE iowa_model SET status='Processing' WHERE id=%s", (candidate,))
    with ThreadPoolExecutor(max_workers=2) as workers:
        results = list(workers.map(lambda _: process_once(connect_to_test_schema), range(2)))
    assert sum(results) == 1
    row = enabled.get(f"/api/v1/iowa/training-runs/{candidate}").json()
    assert row["status"] == "Completed" and len(row["artifact_sha256"]) == 64
    with connect_to_test_schema() as connection:
        connection.execute(
            'UPDATE iowa_model SET artifact=artifact || \'{"method":"other"}\'::jsonb'
        )
    result = enabled.post("/api/v1/iowa/forecast-runs", json={"model_id": candidate, "horizon": 1})
    assert result.status_code == 409
    assert result.json()["error"]["code"] == "IowaArtifactIntegrity"


def test_catboost_matches_phase5_function_and_cpi_requires_vintage(enabled, connect_to_test_schema):
    pytest.importorskip("catboost")
    core, np, pd = research()
    dataset = upload(enabled, sales(60)).json()["id"]
    origin = date(2024, 1, 1)
    months = [shift(origin, delta).isoformat()[:7] for delta in range(-60, 12)]
    days = core.ordering_days(months, "2024-01")
    for scope in ("region", "product", "customer"):
        job = enqueue(enabled, dataset, scope, method="phase5")
        assert process_once(connect_to_test_schema)
        with connect_to_test_schema() as connection:
            model = connection.execute(
                "SELECT artifact FROM iowa_model WHERE id=%s", (job,)
            ).fetchone()[0]
            values, _ = history(connection, dataset, scope, origin)
            labels = eligible(values, origin, scope)
        revenue = np.asarray(actuals(values, origin, range(-60, 0), labels)) / 100
        qty = np.asarray(actuals(values, origin, range(-60, 0), labels, 1))
        expected = core.pooled_boost(revenue, qty, days, scope != "customer")
        assert model["method"] == (
            "pooled_boost_sales" if scope == "customer" else "pooled_boost_calendar"
        )
        for index, entity in enumerate(labels):
            assert model["predictions"][entity] == pytest.approx(expected[:, index])

    record = enabled.post(
        "/api/v1/iowa/external-snapshots",
        json={
            "series": "CPIAUCNS",
            "source": "ALFRED",
            "version": "fixture-future",
            "geography": "US",
            "published_at": "2024-01-02",
            "observations": [{"month": "2023-01-01", "value": 120}],
        },
    )
    assert record.status_code == 201
    fallback_job = enqueue(enabled, dataset, "company", method="phase5")
    assert process_once(connect_to_test_schema)
    saved = enabled.get(f"/api/v1/iowa/training-runs/{fallback_job}").json()["provenance"]
    assert saved["fallback"] == "origin_safe_external_data_unavailable"
    assert saved["method"] == "seasonal_naive"

    observations = {month: 110 + index / 3 for index, month in enumerate(months[-36:-13])}
    vintage = enabled.post(
        "/api/v1/iowa/external-snapshots",
        json={
            "series": "CPIAUCNS",
            "source": "ALFRED",
            "version": "fixture-admissible",
            "geography": "US",
            "published_at": "2023-12-15",
            "observations": [
                {"month": month + "-01", "value": value} for month, value in observations.items()
            ],
        },
    )
    assert vintage.status_code == 201
    assert enqueue(enabled, dataset, "company", method="phase5") == fallback_job
    dataset = upload(enabled, sales(60).replace(b"INV-", b"CPI-")).json()["id"]
    job = enqueue(enabled, dataset, "company", method="phase5")
    assert process_once(connect_to_test_schema)
    with connect_to_test_schema() as connection:
        artifact = connection.execute(
            "SELECT artifact FROM iowa_model WHERE id=%s", (job,)
        ).fetchone()[0]
        values, _ = history(connection, dataset, "company", origin)
        labels = eligible(values, origin, "company")
    prices = core.inflation_path(
        months[-36:], pd.Series({pd.Period(key, freq="M"): n for key, n in observations.items()})
    )
    revenue = np.asarray(actuals(values, origin, range(-24, 0), labels)) / 100
    expected = core.level_forecast(revenue, days[-36:], prices, trend=True)
    assert artifact["method"] == "damped_real_level_trend"
    assert artifact["predictions"][labels[0]] == pytest.approx(expected[:, 0])
