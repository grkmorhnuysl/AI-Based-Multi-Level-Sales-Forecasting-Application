import json

import pytest

from app import automl
from app.model_series import indexed_month


def history(n=72):
    return {indexed_month(24000 + i): int(i % 3 != 0) * (100 + i) * 10000 for i in range(n)}


def test_all_candidates_leakage_and_coverage():
    series = history()
    quantities = {k: int(v > 0) * 2 for k, v in series.items()}
    model, report = automl.run(series, "product", "full", quantities=quantities)
    assert model.fit_end == "2005-12"
    assert report["origins"] == ["2001-12", "2002-12", "2003-12"]
    assert set(report["results"]) == set(automl.IDS)
    for index, origin in enumerate(report["origins"]):
        changed = {k: v if k <= origin else 987643 for k, v in series.items()}
        changed_qty = {k: v if k <= origin else 500 for k, v in quantities.items()}
        _, other = automl.run(changed, "product", "full", quantities=changed_qty)
        for name, result in report["results"].items():
            assert result["status"] == "success"
            assert result["metrics"]["observations"] == 36
            assert result["metrics"]["zero_actuals"] == 12
            prediction = result["folds"][index]["predicted"]
            assert len(prediction) == 12
            assert prediction == other["results"][name]["folds"][index]["predicted"]


def test_audit_is_post_selection():
    series = history()
    _, a = automl.run(series, "company")
    _, b = automl.run({k: v if k < "2005-01" else 0 for k, v in series.items()}, "company")
    for key in ("winner", "recommended", "selected", "production", "origins", "registry"):
        assert a[key] == b[key]
    assert a["audit"]["folds"][0]["predicted"] == b["audit"]["folds"][0]["predicted"]
    assert a["audit"]["metrics"] != b["audit"]["metrics"]
    assert a["audit"]["independent"] is False


def test_promote_and_conservative_fallback():
    data = {m: (100 + i) * 10000 for i, m in enumerate(history(60))}
    _, r = automl.run(data, "company")
    assert r["production"] and r["recommended"] == r["winner"] == "drift"
    _, r = automl.run(dict(list(data.items())[:-12]), "company")
    assert r["winner"] == "drift" and not r["production"]
    assert r["selected"] == "seasonal_naive" and r["recommended"] is None
    _, r = automl.run(dict.fromkeys(history(), 0), "customer")
    assert r["winner"] is None and not r["production"]
    json.dumps(r, allow_nan=False)


def test_uncovered_period_does_not_become_zero():
    data = history(26)
    del data["2000-12"]
    _, r = automl.run(data, "product")
    assert r["profile"]["months"] == 14 and r["profile"]["start"] == "2001-01"
    assert not r["origins"] and not r["production"]
    with pytest.raises(ValueError):
        automl.run(history(11), "company")


def test_manual_round_trip_and_bounds(tmp_path):
    path = tmp_path / "artifact.json"
    model, r = automl.run(history(), "customer", "manual", "ses", {"alpha": 0.5})
    assert not r["production"]
    model.save(path)
    assert automl.AutoModel.decode(path.read_bytes()) == model
    with pytest.raises(ValueError):
        automl.AutoModel.decode(path.read_bytes().replace(b'"ses"', b'"unknown"'))
    with pytest.raises(ValueError):
        model.forecast(13)
    with pytest.raises(ValueError):
        automl.run(history(), "customer", "manual", "ses", {"alpha": 2})
    with pytest.raises(ValueError):
        automl.run(dict.fromkeys(history(), 10), "product", "manual", "tsb")


def test_resume_failure_isolated(monkeypatch):
    checkpoints = {}
    original = automl.estimate

    def faulty(name, *args):
        if name == "drift":
            raise ArithmeticError
        return original(name, *args)

    monkeypatch.setattr(automl, "estimate", faulty)
    _, r = automl.run(history(), "country", progress=checkpoints.__setitem__)
    assert r["results"]["drift"]["status"] == "failed"
    assert r["results"]["extra_trees"]["status"] == "success"
    monkeypatch.setattr(automl, "estimate", original)
    retried = {}
    _, r = automl.run(history(), "country", progress=retried.__setitem__, checkpoints=checkpoints)
    assert list(retried) == ["drift"] and retried["drift"]["status"] == "success"


def test_company_legacy_tie_and_lower_mae():
    series = dict.fromkeys(history(24), 10000)
    assert automl.run(series, "company")[0].algorithm == "seasonal_naive"
    series["2000-01"] = 10100
    assert automl.run(series, "company")[0].algorithm == "naive"
    # Second half favours seasonal naive, but the v1 decision is frozen in June.
    series["2000-08"] = series["2001-08"] = 100000
    assert automl.run(series, "company")[0].algorithm == "naive"


def test_quick_includes_incumbent():
    _, r = automl.run(history(), "company", "quick", reference="extra_trees")
    assert r["reference"] == "extra_trees"
    assert r["results"]["extra_trees"]["status"] == "success"
    assert "tuned_ses" not in r["results"]


def test_error_band_and_price_capability():
    _, report = automl.run(history(96), "product")
    assert "quantity_price" not in report["results"]
    band = report["uncertainty"]
    assert band["origins"] == 5
    for low, p, high in zip(band["lower"], band["point"], band["upper"], strict=True):
        assert 0 <= low <= p <= high
    assert automl.run(history(24), "product")[1]["uncertainty"] is None
