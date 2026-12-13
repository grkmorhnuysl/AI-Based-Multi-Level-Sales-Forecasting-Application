import numpy as np
import pandas as pd
from cereal_signals import calendar, calibrate, issue, signals


def sample():
    rng = np.random.default_rng(15)
    data = rng.uniform(10, 100, (6, 30, 224))
    data[1] = 0.25 * data[0]
    data[4] = 0.8 * data[2]
    data[5] = 0.6 * data[4]
    return data


def test_future_promotion_and_sales_mutation():
    x = sample()
    months = pd.period_range("1993-01", periods=12, freq="M")
    before = issue(x, months)
    x[:, :, calendar(x.shape[-1]) >= months[0]] = 1e7
    after = issue(x, months)
    assert len(before) == 6
    for key, values in before.items():
        assert np.isfinite(values).all() and (values >= 0).all()
        np.testing.assert_array_equal(values, after[key])


def test_missing_history_and_zero_weeks():
    x = sample()
    x[:, :, -32:-6] = np.nan
    x[:, 0, -6:] = 0
    f, base = signals(x)
    assert np.isfinite(f).all() and np.isfinite(base).all()
    widths = np.array([4, 5])
    median = np.tile(widths, (30, 1)).astype(float)
    result = calibrate(x, widths, median, median * 1.25)
    np.testing.assert_allclose(result.sum(0), median.sum(0) * 1.2)
    x[:, :, -1] = np.nan
    np.testing.assert_array_equal(calibrate(x, widths, median, median * 1.25), median)
