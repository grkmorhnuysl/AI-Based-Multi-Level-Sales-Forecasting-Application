from fastapi.testclient import TestClient

from app.canonical_csv import validate_canonical_csv
from app.dataset_import import Metadata
from app.main import app


def test_accounts_and_lab(tmp_path, monkeypatch):
    monkeypatch.setenv("ACCOUNT_DB", str(tmp_path / "accounts.db"))
    data = dict(email="user@example.com", password="Testing123")
    with TestClient(app) as client:
        auth = "/api/v1/auth/"
        assert client.get("/api/v1/datasets/ready").status_code == 401
        assert client.post(auth + "register", json=data).is_success
        assert client.post(auth + "register", json=data).status_code == 409
        assert client.get(auth + "session").json()["email"] == data["email"]
        assert client.post(auth + "logout").is_success
        assert client.get(auth + "session").json()["email"] is None
        assert client.post(auth + "login", json={**data, "password": "wrong123"}).status_code == 401
        assert client.post(auth + "login", json=data).is_success
        for name in ("analist", "planlama"):
            assert client.post(
                auth + "login", json=dict(email=name + "@example.com", password="Demo2026!")
            ).is_success
        scenario = dict(
            seed=42,
            years=5,
            products=5,
            volume=100,
            growth=0,
            season=50,
            peak=12,
            noise=0,
            gaps=0,
            promo=0,
            lift=80,
            shift=0,
            price=20,
            inflation=0,
        )

        def run(**changes):
            result = client.post("/api/v1/synthetic", json={**scenario, **changes}).json()
            Metadata.model_validate(result["metadata"])
            assert validate_canonical_csv(result["csv"].encode()).accepted
            return result

        first = run()
        assert first == run()
        scores = first["scores"]["units"]
        assert scores["seasonal_naive"] == 0 < scores["naive"]
        assert run(season=0)["scores"]["units"]["naive"] == 0
        assert run(season=0, shift=-50)["scores"]["units"]["seasonal_naive"] == 100
        assert run(inflation=20)["scores"]["revenue"]["seasonal_naive"] > 0


def test_lab_history_roundtrip(client):
    import json
    from decimal import Decimal

    scenario = dict(
        seed=42,
        years=5,
        products=3,
        volume=100,
        growth=8,
        season=50,
        peak=12,
        noise=12,
        gaps=45,
        promo=10,
        lift=80,
        shift=-15,
        price=20,
        inflation=5,
    )
    preview = client.post("/api/v1/synthetic", json=scenario).json()

    def upload():
        return client.post(
            "/api/v1/datasets/import",
            data={"metadata": json.dumps(preview["metadata"])},
            files={"file": ("synthetic.csv", preview["csv"].encode(), "text/csv")},
        )

    saved = upload()
    assert saved.is_success, saved.text
    dataset = saved.json()["dataset_id"]
    duplicate = upload()
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["details"]["dataset_id"] == dataset
    for target, metric in (("quantity", "units"), ("revenue", "revenue")):
        history = client.get(
            f"/api/v1/datasets/{dataset}/sales",
            params={"target": target, "start": "2021-01-01", "end": "2026-01-01"},
        )
        assert history.is_success, history.text
        points = history.json()["points"]
        assert [Decimal(p["actual"]) for p in points] == preview[metric]
