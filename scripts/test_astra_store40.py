import numpy as np
import pandas as pd
from astra_phase36 import calendar
from astra_store40 import exposure, forecast, timing


def test_store_weights_missing_and_zero():
    c = np.array(
        [[[0, 0], [0, 0], [1, 0], [-1, -1]], [[0, 0], [0, 0], [2, 0], [-1, -1]]]
    )
    cash = np.zeros_like(c, dtype=float)
    cash[0, :2, 0] = 100
    a = exposure(c, cash)
    assert a[0, 0, 0, 2] == 0.5 and a[1, 0, 0, 2] > 0.5
    assert a[1, 1, 1, 2] == 0.5
    assert np.isnan(a[:, :, :, -1]).all()
    cash[c > 0] = 1e6
    np.testing.assert_allclose(exposure(c, cash), a)
    np.testing.assert_allclose(exposure(c[:, :, ::-1], cash[:, :, ::-1]), a)


def test_timing_matches_week_positions():
    a = np.zeros((2, 5, 3, 52))
    a[1, 0, 1, ::4] = 1
    t = timing(a, [1, 3])
    np.testing.assert_equal(t[:, 1, 1, 0], [1, 0])
    assert not t[:, :, 0, :].any()


def test_future_stores_and_sales_do_not_change_output():
    rng = np.random.default_rng(42)
    months = pd.period_range("1991-01", periods=12, freq="M")
    h = rng.uniform(1, 5, (8, 32, 140))
    h[0] = rng.lognormal(4, 1.3, (32, 140))
    h[6] = rng.binomial(1, 0.2, (32, 140))
    codes = rng.integers(-1, 6, (32, 140, 5))
    cash = rng.uniform(0, 99, codes.shape)
    ids = np.arange(32)
    mask = ids >= 0
    a = forecast(h, ids, (codes, cash), mask, months, {})
    future = calendar(140) >= months[0]
    h[:, :, future] = np.nan
    codes[:, future] = -1
    cash[:, future] = 1e9
    b = forecast(h, ids, (codes, cash), mask, months, {})
    for key in a:
        np.testing.assert_array_equal(a[key], b[key])


def test_incomplete_duplicate_misaligned_traffic():
    from astra_traffic41 import daily

    d = pd.DataFrame(
        {
            "week": 1,
            "date": pd.date_range("1989-09-14", periods=7).strftime("%y%m%d"),
            "store": 1,
            "custcoun": 0,
        }
    )
    values, stats = daily(d)
    assert stats["complete"] == 1 and values[0, 1] == 0
    for bad in [
        d.iloc[:-1],
        pd.concat([d, d.iloc[:1]]),
        d.assign(week=2),
        d.assign(custcoun=-1),
    ]:
        assert np.isnan(daily(bad)[0][0, 1])


def test_traffic_matched_stores():
    from astra_traffic41 import indicators

    c = np.zeros((1, 78, 2))
    cash = np.ones_like(c) * 10
    visits = np.full((78, 2), 100.0)
    visits[:, 1] = np.nan
    visits[-26:, 0] = 200
    cov, x = indicators(c, cash, visits)
    np.testing.assert_allclose(cov[0, :3], [0.5, 1, 1])
    np.testing.assert_allclose(x[0, :3], [200, 0.05, 2])
    cash[:, :, 1] = 999
    np.testing.assert_allclose(indicators(c, cash, visits)[1], x)


def test_traffic_future_invariance():
    from astra_traffic41 import forecast as traffic_forecast

    rng = np.random.default_rng(42)
    months = pd.period_range("1991-01", periods=12, freq="M")
    h = rng.uniform(1, 5, (8, 32, 140))
    h[0] = rng.lognormal(4, 1.3, (32, 140))
    codes = rng.integers(-1, 6, (32, 140, 5))
    cash = rng.uniform(0, 99, codes.shape)
    counts = rng.uniform(100, 500, (140, 5))
    ids = np.arange(32)
    prob = rng.random((32, 12))

    def issue():
        return traffic_forecast(
            h, ids, (codes, cash), counts, ids >= 0, months, {}, prob
        )

    a = issue()
    future = calendar(140) >= months[0]
    h[:, :, future] = np.nan
    counts[future] = 1e9
    cash[:, future] = 1e8
    codes[:, future] = -1
    b = issue()
    for key in a:
        np.testing.assert_array_equal(a[key], b[key])


def test_footprint_keeps_recorded_zero_and_skips_unknown_weeks():
    from astra_footprint42 import history_adjustment

    code = np.zeros((1, 27, 2), int)
    code[:, 0] = -1
    code[:, 1:21, 1] = -1
    p = np.ones((1, 12))
    forecast, base, shops = history_adjustment(code, p)
    np.testing.assert_allclose(base, [32 / 26])
    np.testing.assert_allclose(forecast, 2 * 26 / 32)
    assert shops.all()


def test_diagnostic_separates_revenue_and_shortfall():
    from astra_footprint42 import diagnostic

    c = np.zeros((1, 2, 2))
    cash = np.array([[[10.0, 3.0], [10.0, 40.0]]])
    y = np.array([[13.0, np.nan]])
    dates = np.array([0, 1])
    result = diagnostic(
        c,
        cash,
        dates,
        dates,
        y,
        np.array([[12.0, 5.0]]),
        np.array([2.0]),
        np.array([[True, False]]),
    )
    assert result["new"] == 3 and result["overlap"] == 1
    assert result["short"] == 1 and result["abs"] == 1
