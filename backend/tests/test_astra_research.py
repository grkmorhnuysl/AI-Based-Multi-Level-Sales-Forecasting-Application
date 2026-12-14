import hashlib
import json

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.astra_research import register_iowa_research


def test_isolated_research_route(monkeypatch, tmp_path):
    url = "/api/v1/research/iowa/2021/001"
    monkeypatch.delenv("ASTRA_IOWA_2021_SHA256", raising=False)
    app = FastAPI()
    register_iowa_research(app)
    assert TestClient(app).get(url).status_code == 404
    monkeypatch.setenv("MODEL_ARTIFACT_DIR", str(tmp_path))
    path = tmp_path / "astra-iowa" / "2021.json"
    path.parent.mkdir()
    products = {str(i).zfill(3): [0] * 12 for i in range(2166)}

    def client_for(currency):
        path.write_text(
            json.dumps(
                {
                    "products": products,
                    "model": "IA-FWD-03",
                    "origin": "2021-01",
                    "currency": currency,
                    "research_only": True,
                }
            )
        )
        monkeypatch.setenv("ASTRA_IOWA_2021_SHA256", hashlib.sha256(path.read_bytes()).hexdigest())
        app = FastAPI()
        register_iowa_research(app)
        return TestClient(app)

    client = client_for("USD")
    assert client.get(url).json()["points"][-1] == {"month": "2021-12", "revenue": 0}
    assert client.get(url + "x").status_code == 404
    path.write_text("{}")
    assert client.get(url).status_code == 503
    assert client_for("GBP").get(url).status_code == 503
    products["001"] = [0] * 11
    assert client_for("USD").get(url).status_code == 503
