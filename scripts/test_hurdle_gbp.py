"""Offline regression tests. Set PYTHONPATH to backend;scripts."""

import numpy as np
import pandas as pd
import pytest
from hurdle_gbp import allocate, blocks, fit_window, measure, train


def test_future_mutation_leaves_every_forecast_unchanged():
    rng = np.random.default_rng(42)
    panel = rng.integers(0, 9, (60, 24)).astype(float) * 10000
    prior = train(panel[:, :12], rounds=2)
    before = fit_window(panel, panel.sum(0), 12, 12, prior)
    panel[:, 12:] = 1e10
    after = fit_window(panel, panel.sum(0), 12, 12, prior)
    assert len(before) == 8
    for name, values in before.items():
        assert values.shape == (60, 12)
        np.testing.assert_array_equal(values, after[name])


def test_incomplete_and_invalid_weeks_are_unknown():
    frame = pd.DataFrame(
        {
            "STORE": 1,
            "UPC": 2,
            "WEEK": range(1, 12),
            "OK": 1,
            "PRICE": 3,
            "QTY": 2,
            "MOVE": 4,
        }
    )
    frame.loc[4, "OK"] = 0
    result = blocks(frame, 1, 3)
    np.testing.assert_equal(result, [[24, np.nan, np.nan]])
    with pytest.raises(ValueError, match="Duplicate"):
        blocks(pd.concat([frame, frame]), 1, 3)


def test_monthly_allocation_preserves_each_budget_and_handles_zero():
    ref = np.array([[2.0, 5.0], [4.0, 8.0]])
    actual = allocate(np.array([[1.0, 0.0], [1.0, 0.0]]), ref)
    np.testing.assert_equal(actual, [[3, 5], [3, 8]])


@pytest.mark.parametrize(
    "matrix", [np.empty((0, 12)), np.zeros((5, 12)), np.full((5, 12), np.nan)]
)
def test_training_requires_observations(matrix):
    with pytest.raises(ValueError):
        train(matrix)


def test_metrics_keep_zero_sales_and_do_not_cancel_errors():
    result = measure(np.array([0.0, 10.0]), np.array([4.0, 6.0]))
    assert result["wape"] == 80
    assert result["bias"] == 0
