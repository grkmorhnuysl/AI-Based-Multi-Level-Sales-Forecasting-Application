import numpy as np
import pandas as pd
import pytest
from astra_pace import BASE, daily_features, fit
from astra_pace_data import cache


def test_boundary_and_velocity():
    end = (pd.Timestamp("2013-01-01") - BASE).days
    df = pd.DataFrame(
        {
            "day": end - np.array([84, 28, 7, 1, 0, 0]),
            "units": [2, 4, 7, 9, 100, 500],
            "item": ["a"] * 5 + ["b"],
            "rows": [1] * 6,
        }
    )
    f = daily_features(df, 12)
    assert list(f.index) == ["a"]
    row = f.loc["a"]
    assert (row.volume7, row.volume28, row.volume84) == (16, 20, 22)
    assert row.peak28 == 9 / 20 and row.age == 84 and row.gap == 1
    assert row.rate7 == 16 / 7
    with pytest.raises(ValueError):
        cache(2021, "")


def test_daily_forecast_cannot_see_later_days_or_later_products():
    rng = np.random.default_rng(5)
    panel = rng.uniform(1, 20, (4, 31, 36))
    panel[:, 30, :24] = 0
    ids = np.arange(31).astype(str)
    dates = (pd.date_range("2012-01-01", periods=36, freq="MS") - BASE).days
    frame = pd.DataFrame(
        [
            (k, day, i + 1, 1)
            for k in ids
            for i, day in enumerate(dates)
            if k != "30" or i >= 24
        ],
        columns=["item", "day", "units", "rows"],
    )

    def issue():
        return fit(panel, ids, lambda t: daily_features(frame, t), 24)

    a, p, _ = issue()
    panel[:, :, 24:] = np.nan
    frame.loc[frame.day >= dates[24], ["units", "rows"]] = 100000
    frame.loc[frame.day >= dates[24], "item"] = "unseen"
    b, q, _ = issue()
    assert not a[-1]
    np.testing.assert_array_equal(a, b)
    for k in p:
        assert p[k].shape == (30, 12)
        np.testing.assert_array_equal(p[k], q[k])
