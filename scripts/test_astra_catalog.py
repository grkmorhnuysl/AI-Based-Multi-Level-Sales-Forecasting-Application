import numpy as np
import pandas as pd
from astra_catalog import issue, snapshot
from astra_catalog_limits import best_factor
from astra_repeat import fit
from astra_store_history import summarize


class Frozen:
    def inplace_predict(self, x):
        return x[:, 14]


def test_future_does_not_change_forecast_or_membership():
    panel = np.random.default_rng(1).uniform(1, 10, (4, 32, 36))
    panel[:, 1, :23] = 0
    panel[:, -1, :24] = 0
    ids = np.arange(32).astype(str)
    args = ids, 24, ids[:1], np.ones((1, 12)), Frozen()
    a = issue(panel, *args)
    panel[:, :, 24:] = np.nan
    b = issue(panel, *args)
    for key in a:
        np.testing.assert_array_equal(a[key], b[key])
    assert len(a["ids"]) == 31 and a["recent"][1]
    assert a["life"].shape == (31, 12)
    assert snapshot(panel[:, 1:2, :24])[1][0] == panel[0, 1, 23]


def test_store_dates():
    data = pd.DataFrame(
        {
            "month": [0, 2, 10, 11, 12],
            "store": ["00", "00", "00", "01", "01"],
            "item": ["a"] * 5,
            "units": [1, 2, 3, 4, 100],
        }
    )
    a = summarize(data, 12)
    pd.testing.assert_frame_equal(a, summarize(data.iloc[:-1], 12))
    assert a.loc["a", "retention"] == 0.5
    assert a.loc["a", "single"] == 0.4
    assert a.loc["a", "repeat"] == 0.5


def test_repeat_fit_closed_history():
    h = np.random.default_rng(2).uniform(1, 10, (4, 24, 24))
    ids = np.arange(24).astype(str)
    data = pd.DataFrame(
        {
            "item": np.repeat(ids, 36),
            "month": np.tile(np.arange(36), 24),
            "store": "a",
            "units": 1,
        }
    )

    def lookup(cut):
        assert cut <= 24
        return summarize(data, cut)

    a, _ = fit(h, ids, lookup)
    data.loc[data.month >= 24, "units"] = 10000
    b, _ = fit(h, ids, lookup)
    for key in a:
        np.testing.assert_array_equal(a[key], b[key])


def test_best_scalar_includes_zeros():
    p = np.array([[0, 2, 1], [0, 0, 0]], float)
    y = np.array([[5, 6, 12], [1, 2, 3]], float)
    assert best_factor(y, p).ravel().tolist() == [3, 0]
