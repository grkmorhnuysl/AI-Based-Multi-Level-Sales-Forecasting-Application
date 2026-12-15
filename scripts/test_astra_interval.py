import numpy as np
import pytest
from astra_interval import bounds, calibrate, groups


def test_calibration_does_not_accept_evaluation_labels():
    d = {
        "past": np.ones((2, 12)) * 10,
        "p": np.ones((2, 12)) * 2,
        "y": np.ones((2, 12)) * 12,
    }
    with pytest.raises(ValueError):
        calibrate({2018: d})
    q = calibrate({2015: d})
    lo, hi = bounds(d["past"], d["p"], q["grouped"])
    np.testing.assert_array_equal(lo, np.zeros_like(lo))
    np.testing.assert_array_equal(hi, d["y"])
    assert np.all(q["pooled"] == 1)


def test_interval_groups_use_past_and_horizon():
    past = np.ones((2, 12))
    past[1, :6] = 0
    _, g = groups(past)
    assert g[0].tolist() == [0] * 3 + [1] * 3 + [2] * 6
    assert g[1].tolist() == [3] * 3 + [4] * 3 + [5] * 6
