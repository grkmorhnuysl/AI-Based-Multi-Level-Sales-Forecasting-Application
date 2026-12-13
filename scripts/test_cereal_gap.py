import numpy as np
import pandas as pd
from cereal_gap import calendar, choose, levels, mask_gap, window


def test_missing_weeks_leave_six_recent_and_keep_zero_sales():
    raw = np.arange(52, dtype=float).reshape(1, -1)
    raw[:, -6:] = 0
    masked = mask_gap(raw)
    assert np.isnan(masked).sum() == 26
    assert np.isfinite(raw).all()
    assert levels(masked)["recent"][0] == 0
    assert levels(masked)["recency"][0] == 14 / 6


def test_later_outcomes_do_not_change_forecasts():
    x = np.random.default_rng(42).uniform(10, 50, (4, 10, 225))
    start = "1993-01"
    _, expected, actual = window(x, start, 12, True)
    x[:, :, calendar(225) >= pd.Period(start, freq="M")] *= 1000
    _, after, changed = window(x, start, 12, True)
    assert not np.array_equal(actual, changed)
    for key in expected:
        np.testing.assert_array_equal(expected[key], after[key])


def test_selection_rejects_excess_bias_on_single_window():
    rows = [
        {"model": "a", "wape": 28, "bias": 0},
        {"model": "a", "wape": 25, "bias": -11},
        {"model": "b", "wape": 29, "bias": 9},
    ]
    assert choose(rows) == "b"
