import numpy as np
import pandas as pd
from astra_cereal import calendar, cohort, distribution, forecast, quantile
from astra_report import metrics


def test_forward_invariance():
    months = pd.period_range("1992-01", periods=12, freq="M")
    dates = calendar(190)
    rng = np.random.default_rng(7)
    cash = rng.gamma(2, 100, (18, len(dates)))
    cash[0, 85:115] = 0
    panel = np.stack(
        [
            cash,
            cash * (rng.random(cash.shape) < 0.2),
            np.full_like(cash, 20),
            cash / 3,
            np.full_like(cash, 12),
            np.full_like(cash, 9),
        ]
    )
    panel[:, 1, dates == "1990-02"] = np.nan
    frozen = cohort(panel)
    assert not frozen[1] and frozen[0]
    first = forecast(panel[:, frozen], months)
    panel[:, :, dates >= months[0]] = 1e10
    panel[:, :, dates >= months[4]] = np.nan
    np.testing.assert_array_equal(frozen, cohort(panel))
    second = forecast(panel[:, frozen], months)
    for a, b in zip(first, second, strict=True):
        for key in a:
            np.testing.assert_array_equal(a[key], b[key])
    assert np.all(first[1]["upper"] >= first[1]["lower"])
    assert first[0]["direct"].shape == (17, 12)


def test_distribution_mass():
    x = np.arange(200)[:, None]
    y = np.zeros(200)
    y[-20:] = 9
    cdf = distribution(x, x, y, np.ones(len(y)))
    np.testing.assert_allclose(cdf[:, -1], 1)
    assert (np.diff(cdf, axis=1) >= 0).all()
    assert (quantile(cdf, 0.1) <= quantile(cdf, 0.9)).all()


def test_zero_vs_unknown():
    result = metrics(np.array([0, 5, np.nan]), np.array([1, 5, 1000]))
    assert result["n"] == 2 and result["wape"] == 20
    assert np.isnan(metrics(np.zeros(3), np.ones(3))["wape"])
