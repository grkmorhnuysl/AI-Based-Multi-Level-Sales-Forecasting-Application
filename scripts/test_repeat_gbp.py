"""Run with PYTHONPATH=backend;scripts."""

import numpy as np
import pandas as pd
from repeat_gbp import best_rescale, issue


def test_cutoff_and_cohort():
    rng = np.random.default_rng(123)
    data = pd.DataFrame(
        [
            (i, m, j, rng.integers(1, 40) * 10000)
            for i in range(30)
            for m in range(24)
            for j in (1, 2)
            if (i or m >= 1) and (m % 2 == 0 or rng.random() > 0.5)
        ],
        columns=["id", "month", "partner", "units"],
    )
    data["invoice_no"] = data.index
    data["sale_date"] = [
        pd.Timestamp("2009-12-01") + pd.DateOffset(months=m, days=j)
        for m, j in zip(data.month, data.partner, strict=True)
    ]

    def evaluate():
        values = data.groupby(["id", "month"]).units.sum().unstack(fill_value=0)
        return issue(
            data, values, values.sum(axis=0).to_numpy(float), 12, 12, "product"
        )

    keys, expected = evaluate()
    assert 0 not in keys and len(keys) == 29
    data.loc[data.month >= 12, "units"] *= 10000
    data.loc[data.month >= 12, "partner"] = 999
    again, actual = evaluate()
    assert keys.equals(again)
    for name, pred in actual.items():
        np.testing.assert_array_equal(pred, expected[name])
        np.testing.assert_allclose(pred.sum(axis=0), actual["xgb"].sum(axis=0))
        assert pred.shape == (29, 12)
        assert np.isfinite(pred).all() and (pred >= 0).all()


def test_oracle_is_only_a_scaling_bound():
    actual = np.array([[4.0, 5.0, 100.0], [0.0, 1.0, 2.0]])
    pred = np.array([[2.0, 2.0, 1.0], [0.0, 0.0, 0.0]])
    np.testing.assert_equal(
        best_rescale(actual, pred), [[5.0, 5.0, 2.5], [0.0, 0.0, 0.0]]
    )
