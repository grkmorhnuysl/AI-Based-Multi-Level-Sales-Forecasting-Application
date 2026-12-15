import numpy as np
import pandas as pd
import pytest
from astra_plan31 import block, calendar, forecast


def test_plan31_no_future_and_cutoff():
    months = pd.period_range("1992-01", periods=12, freq="M")
    dates = calendar(175)
    data = np.random.default_rng(42).uniform(1, 3, size=(8, 10, 175))
    mask = np.ones(10, dtype=bool)
    data[0] *= 50
    data[6] *= 0.2

    def issue():
        return forecast(data[:, :, dates < months[0]], mask, months, {})[0]

    first = issue()
    data[:, :, dates >= months[0]] = np.nan
    second = issue()
    assert set(first) == {"plain", "scenario"}
    for key in first:
        np.testing.assert_array_equal(first[key], second[key])
        assert first[key].shape == (10, 12)
    with pytest.raises(ValueError, match="Cutoff"):
        forecast(data, mask, months, {})


def test_plan31_plan_only():
    plan = np.array([[[0, 0.5], [0, np.nan]], [[3, 2], [2, 4]]])
    np.testing.assert_allclose(
        block(plan, np.array([2, 4])),
        [[0.25, 0.5, 1.25, 1], [np.nan, np.nan, 0.75, 0.5]],
    )


def test_cycle_53_week_window():
    from astra_cycle32 import design

    dates = calendar(399)
    start = next(
        m
        for m in dates.unique()[25:-13]
        if ((dates >= m) & (dates < m + 12)).sum() == 53
    )
    h = np.ones((8, 3, (dates < start).sum()))
    months = pd.period_range(start, periods=12, freq="M")
    q = list(design(h, months))
    # The last week shifted back 52 weeks still belongs to the forecast year.
    assert np.isnan(q[-1][0][:, -7:-3]).all()
    assert np.isfinite(q[0][0][:, -7:-3]).all()


def test_cycle_changing_target_weeks():
    from astra_cycle32 import forecast

    months = pd.period_range("1992-01", periods=12, freq="M")
    dates = calendar(175)
    data = np.random.default_rng(42).uniform(1, 3, size=(8, 10, 175))
    past = dates < months[0]
    mask = np.ones(10, dtype=bool)
    a = forecast(data[:, :, past], mask, months, {})
    data[:, :, ~past] = 1e8
    b = forecast(data[:, :, past], mask, months, {})
    np.testing.assert_array_equal(a, b)
    with pytest.raises(ValueError, match="Cutoff"):
        forecast(data[:, :, : past.sum() + 1], mask, months, {})
