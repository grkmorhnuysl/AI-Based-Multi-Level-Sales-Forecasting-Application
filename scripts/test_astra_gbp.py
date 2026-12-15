import numpy as np
import pandas as pd
from astra_gbp import predict, quantile, reconcile


def test_budget_and_no_demand():
    p = np.array([[0.25, 0.75], [0.75, 0.1]])
    grid = np.tile([1, 2, 3, 4, 5], (2, 2, 1))
    assert quantile(p, grid, 0.5)[0, 0] == 0
    budget = np.array([[1.0, 300], [2.0, 50]])
    reconciled, q = reconcile(p, grid, budget)
    np.testing.assert_allclose(reconciled.sum(0), budget.sum(0))
    assert 0 < q[0] < 1 and q[1] == 1
    np.testing.assert_array_equal(reconcile(p, grid * 0, budget)[0], budget)


def test_only_pre_cutoff_gbp_rows():
    rng = np.random.default_rng(4)
    d = pd.DataFrame(
        [
            (str(i), str((i + j) % 35), month, rng.integers(1, 90) * 10000)
            for i in range(35)
            for month in range(24)
            for j in range(2)
            if month % 2 == 0 or rng.random() < 0.25
        ],
        columns=["product_id", "customer_id", "month", "units"],
    )
    d["invoice_no"] = d.index
    d["sale_date"] = [
        pd.Timestamp("2009-12-01") + pd.DateOffset(months=m) for m in d.month
    ]
    for scope in ["product", "customer"]:
        altered = d.copy()
        altered.loc[d.month >= 12, "units"] *= 1000
        altered.loc[d.month >= 12, ["product_id", "customer_id"]] = "future-only"
        keys, models, q = predict(d, scope)
        keys2, models2, q2 = predict(altered, scope)
        assert keys.equals(keys2)
        np.testing.assert_array_equal(q, q2)
        for name, values in models.items():
            np.testing.assert_array_equal(values, models2[name])
            assert values.shape == (35, 12)
            np.testing.assert_allclose(values.sum(0), models["calendar"].sum(0))
