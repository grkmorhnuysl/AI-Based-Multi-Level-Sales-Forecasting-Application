import numpy as np
import pandas as pd
import pytest
from astra_adoption import curves, design, learn


def test_maturity_and_refills():
    stores = pd.DataFrame(
        [
            ("x", "a", 20, 4),
            ("x", "a", 21, 2),
            ("x", "a", 23, 1),
            ("x", "b", 22, 8),
            ("x", "c", 23, 5),
            ("x", "c", 24, 99),
            ("y", "b", 23, 3),
        ],
        columns=["item", "store", "month", "units"],
    )
    a = curves(stores, 24, ["x", "y"])
    np.testing.assert_allclose(
        a[0, 2:], [1 / 3, 2 / 3, 1 / 2, 2 / 12, 2 / 3, 1 / 3, 1, 3 / 4]
    )
    assert np.isnan(a[1, 4]) and np.isnan(a[1, 8])
    np.testing.assert_array_equal(
        a, curves(stores.iloc[[0, 1, 2, 3, 4, 6]], 24, ["x", "y"])
    )


def test_cutoff_invariance_and_eligibility(tmp_path):
    rng = np.random.default_rng(42)
    panel = rng.uniform(1, 50, (4, 60, 48))
    panel[:, :30, :12] = 0
    panel[:, 30:, :24] = 0
    ids = np.arange(60).astype(str)
    store = pd.DataFrame(
        dict(item=ids, store="a", month=[14] * 30 + [27] * 30, units=2)
    )

    def lookup(t):
        assert t in (24, 36)
        return design(panel[:, :, :t], ids, store)

    a, p, _ = learn(panel, 36, lookup, tmp_path)
    assert a.sum() == 30 and a[30:].all()
    panel[:, :, 36:] = np.nan
    store.loc[len(store)] = ["31", "a", 36, 9999]
    b, q, _ = learn(panel, 36, lookup, tmp_path)
    np.testing.assert_array_equal(a, b)
    for k in p:
        np.testing.assert_array_equal(p[k], q[k])
    with pytest.raises(ValueError):
        learn(panel, 35, lookup, tmp_path)


def test_reach_fixed_origin(tmp_path):
    from astra_reach import learn as reach

    panel = np.random.default_rng(12).uniform(1, 50, (4, 60, 48))
    panel[:, :30, :12] = 0
    panel[:, 30:, :24] = 0
    panel[:, :10, 24:] = 0
    ids = np.arange(60).astype(str)
    store = pd.DataFrame(
        dict(item=ids, store="a", month=[14] * 30 + [27] * 30, units=2)
    )

    def lookup(t):
        return design(panel[:, :, :t], ids, store)

    first = reach(panel, 36, lookup, tmp_path)
    panel[:, :, 36:] = np.nan
    second = reach(panel, 36, lookup, tmp_path)
    for a, b in zip(first[:-1], second[:-1], strict=True):
        np.testing.assert_array_equal(a, b)
    panel[0, 0, 24] = 33
    with pytest.raises(ValueError, match="Invalid sales"):
        reach(panel, 36, lookup, tmp_path)
