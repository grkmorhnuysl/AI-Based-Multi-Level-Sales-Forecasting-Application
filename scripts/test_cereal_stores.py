import numpy as np
import pandas as pd
import pytest
from cereal_pace import calendar
from cereal_stores import decompose, issue, trailing


def test_missing_is_not_a_zero_week():
    x = np.array([[[1.0, 2.0, 0.0, np.nan, 4.0]]])
    np.testing.assert_equal(trailing(x, 3), [[[2, 0, 4]]])
    with pytest.raises(ValueError):
        trailing(x, 5)


def test_store_reach_and_outliers():
    x = np.ones((6, 2, 26))
    x[0] = 100
    x[4] = 10
    x[0, 0, :4] = 1e6
    x[4, 1] = 0
    x[0, 1] = 0
    np.testing.assert_equal(decompose(x)["trim"], [100, 0])


def test_no_future_weeks_enter_correction():
    data = np.random.default_rng(42).uniform(5, 20, (6, 8, 224))
    data[1] = 0.25 * data[0]
    months = pd.period_range("1993-01", periods=12, freq="M")
    first = issue(data, months)
    data[:, :, calendar(224) >= months[0]] = 1e8
    second = issue(data, months)
    for name, pred in first.items():
        np.testing.assert_array_equal(pred, second[name])
        assert pred.shape == (8, 12)
        assert np.isfinite(pred).all() and (pred >= 0).all()
