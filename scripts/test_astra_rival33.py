import numpy as np
import pandas as pd
from astra_rival33 import calendar, combine, forecast, weights


def test_exposure_excludes_self_and_disjoint_stores():
    h = np.zeros((8, 4, 52))
    stores = np.zeros((4, 52, 2))
    stores[:3, :, 0] = 1
    stores[3, :, 1] = 1
    flag = np.arange(52) % 2
    h[0, 0] = 100 - 90 * flag
    h[6, 1] = flag
    h[6, 2] = 1 - flag
    h[6, 3] = flag
    w = weights(h, stores, np.ones(4))
    np.testing.assert_allclose(w[0], [0, 1, 0, 0])
    assert not np.diag(w).any()
    h[6, 0] = flag
    assert not weights(h, stores, np.ones(4))[0].any()


def test_mixture_quantile():
    p = np.array([0, 0.25, 0.5, 1])
    low = np.tile([9, 5, 7], (4, 1))
    high = np.tile([19, 11, 15], (4, 1))
    q, s = combine(p, low, high, np.full(4, 10))
    np.testing.assert_allclose(q, [5.5, 7 + 1 / 3, 11, 15.5])
    np.testing.assert_allclose(s, 15)


def test_rival_future_invariance():
    rng = np.random.default_rng(42)
    months = pd.period_range("1991-01", periods=12, freq="M")
    data = rng.uniform(1, 5, (8, 32, 140))
    data[0] = rng.lognormal(4, 1.3, (32, 140))
    data[6] = rng.binomial(1, 0.2, (32, 140))
    shops = rng.integers(0, 2, (32, 140, 5))
    mask = np.ones(32, dtype=bool)
    before = forecast(data, shops, mask, months, {})
    future = calendar(140) >= months[0]
    data[:, :, future] = np.nan
    shops[:, future] = 0
    after = forecast(data, shops, mask, months, {})
    for key in before:
        np.testing.assert_array_equal(before[key], after[key])


def test_hindsight_bounds_ignore_unknowns_but_keep_zero():
    from astra_choice34 import bounds

    y = np.array([[0.0, 10.0, np.nan], [4.0, 4.0, 4.0]])
    p = np.array(
        [[[1.0, 1.0, 5.0], [3.0, 3.0, 3.0]], [[9.0, 9.0, 7.0], [6.0, 6.0, 6.0]]]
    )
    assert bounds(y, p) == (13, 2)


def test_timing_diagnostic_keeps_missing_and_zero_median_unselected():
    from astra_timing35 import cases

    y = np.array([[np.nan, 10.0, 30.0, 0.0]])
    p = np.ones_like(y)
    out, n, k = cases(
        y, p, np.array([[1.0, 0.0, 3.0, 2.0]]), np.array([[1.0, 1.0, 0.7, 0.8]]), p * 5
    )
    assert (n, k) == (1, 0)
    np.testing.assert_array_equal(out["oracle_count"], [[1, 1, 1, 5]])
    np.testing.assert_array_equal(out["oracle_time"], [[1, 1, 5, 1]])
    np.testing.assert_array_equal(out["oracle_amount"], [[1, 1, 30, 1]])
