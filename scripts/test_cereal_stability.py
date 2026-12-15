import cereal_stability as cs
import numpy as np
import pandas as pd
import pytest


def test_missing_actual_uses_same_mask_but_missing_prediction_is_rejected():
    a = np.array([[5.0, np.nan], [0.0, 5.0]])
    p = np.array([[4.0, 300.0], [1.0, 5.0]])
    row = cs.compare(a, {"m": p}, [1])[0]
    assert row["n"] == 3 and row["coverage"] == 0.75
    assert row["wape"] == 20 and row["bias"] == 0 and row["passes"]
    p[0, 1] = np.nan
    with pytest.raises(ValueError):
        cs.compare(a, {"m": p}, [1])


def test_dates_keep_different_horizons_separate():
    dates = list(cs.starts())
    assert [len(m) for _, m in dates] == [12] * 29 + [6]
    assert str(dates[-2][1][-1]) == "1997-04"
    assert dates[20][1][-1] < dates[21][1][0]


def test_resampling_keeps_identical_forecasts_tied(tmp_path, monkeypatch):
    monkeypatch.setattr(cs, "DEST", tmp_path)
    actual = np.array([[2.0, 3.0], [4.0, 5.0]])
    p = actual * 0.9
    rows = []
    for start in ("1992-01", "1992-02"):
        for row in cs.compare(actual, {"promo": p, "same": p}, [0]):
            rows.append({"start": start, "group": "early", **row})
    errors = np.stack([np.stack([actual.sum(1), abs(p - actual).sum(1)])] * 4)
    cs.summarize(pd.DataFrame(rows), errors)
    s = pd.read_csv(tmp_path / "summary.csv")
    assert (s[["wins", "lower", "upper", "delta"]] == 0).all().all()
