import numpy as np
import pandas as pd
from astra_group import keys_at, factors
from astra_pulse_check import limits


def test_point_in_time_labels():
    labels = pd.DataFrame(
        dict(
            item_no=["p", "p"],
            month=[11, 12],
            category_code=["a", "b"],
            vendor_number=["1", "2"],
        )
    )
    np.testing.assert_array_equal(
        keys_at(labels, ["p", "q"], 12), [["a", "1"], ["", ""]]
    )


def test_calibration_uses_only_last_three_closed_years():
    keys = np.array([["a", ""]] * 10)
    p = np.ones((10, 12))
    p[0] = 20
    y = p.copy()
    y[0, 0] = 40
    history = {t: (keys, p, y) for t in range(2015, 2018)}
    history[2018] = history[2014] = (keys, p, p * np.nan)
    w = factors(history, 2018, keys, 0)
    np.testing.assert_array_equal(w[:, 0], 1.5)
    np.testing.assert_array_equal(w[:, 1:], 1.0)
    np.testing.assert_array_equal(factors(history, 2018, keys, 1), 1.0)
    history[2016] = (keys[:-1], p[:-1], y[:-1])
    np.testing.assert_array_equal(factors(history, 2018, keys, 0), 1.0)


def test_bound_keeps_small_groups_and_inactive():
    p = np.ones((12, 12))
    y = 2 * p
    keys = np.array(["a"] * 11 + ["b"])
    mask = np.ones(12, bool)
    mask[0] = False
    n, m, b, peer = limits(y, p, mask, keys)
    assert (n, m) == (1, 10)
    np.testing.assert_allclose([b, peer], 100 / 12)
