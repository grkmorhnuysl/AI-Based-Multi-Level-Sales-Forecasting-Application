import numpy as np
import pandas as pd
from cereal_residual import collect, correct


def sample(start):
    rng = np.random.default_rng(45)
    return {
        "months": pd.period_range(start, periods=12, freq="M"),
        "base": np.ones((194, 12)) * 10,
        "prior": np.ones((194, 12)) * 11,
        "x": rng.random((194, 12, 5)),
        "actual": rng.uniform(1, 25, (194, 12)),
    }


def test_unclosed_outcomes_cannot_change_calibration():
    old = sample("1992-01")
    current = sample("1992-07")
    before = correct(current, [old])
    old["actual"][:, 6:] = 1e9
    current["actual"][:] = np.nan
    after = correct(current, [old])
    for name, pred in before.items():
        np.testing.assert_array_equal(pred, after[name])
    np.testing.assert_allclose(after["balanced"].sum(0), current["prior"].sum(0))
    assert not np.array_equal(after["learned"], current["base"])


def test_missing_or_zero_predictions_excluded():
    old = sample("1992-01")
    old["actual"][0, 0] = np.nan
    old["base"][1, 0] = 0
    _, labels, _ = collect([old], old["months"][1])
    assert len(labels) == 192 and np.isfinite(labels).all()


def test_cold_start_preserves_base():
    current = sample("1992-01")
    assert collect([current], current["months"][0]) is None
    np.testing.assert_equal(correct(current, [])["learned"], current["base"])


def test_selective_correction_never_exceeds_cap():
    old = sample("1992-01")
    current = sample("1993-01")
    old["actual"][:] = 15
    result = correct(current, [old])
    np.testing.assert_allclose(result["selective"], current["base"] * 1.1)
    old["actual"][:] = 5
    result = correct(current, [old])
    np.testing.assert_allclose(result["selective"], current["base"])
    np.testing.assert_allclose(result["bounded"], current["base"])
