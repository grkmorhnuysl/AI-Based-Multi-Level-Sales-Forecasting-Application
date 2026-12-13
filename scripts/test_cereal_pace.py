import numpy as np
import pandas as pd
from cereal_pace import calendar, issue, monthly, premium


def test_issue_does_not_read_later_sales_or_promotions():
    rng = np.random.default_rng(42)
    data = rng.uniform(1, 10, (4, 15, 225))
    data[1] *= 0.1
    months = pd.period_range("1993-01", periods=12, freq="M")
    before = issue(data, months)
    data[:, :, calendar(225) >= months[0]] = 1e6
    after = issue(data, months)
    for method, pred in before.items():
        assert pred.shape == (15, 12)
        assert np.isfinite(pred).all() and (pred >= 0).all()
        np.testing.assert_array_equal(pred, after[method])


def test_unknown_week_invalidates_only_affected_month():
    months = pd.period_range("1990-01", periods=2, freq="M")
    data = np.ones((2, 32))
    data[0, np.flatnonzero(calendar(32) == months[0])[0]] = np.nan
    total, width = monthly(data, months)
    assert np.isnan(total[0, 0])
    assert total[0, 1] == width[1]
    np.testing.assert_array_equal(total[1], width)


def test_promo_cap_and_no_history():
    data = np.ones((4, 2, 52))
    data[:, 0] = np.nan
    np.testing.assert_allclose(premium(data), [[0], [0.35]])
