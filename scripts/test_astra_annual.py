import numpy as np
import pytest
from astra_annual import allocate, forecast


def test_fixed_origin(tmp_path):
    panel = np.random.default_rng(42).uniform(1, 100, (4, 64, 54))
    panel[:, 0, :42] = 0
    panel[:, 1, 30:34] = 0
    a, p, _ = forecast(panel, 42, tmp_path)
    panel[:, :, 42:] = np.nan
    b, q, _ = forecast(panel, 42, tmp_path)
    assert not a[:2].any()
    np.testing.assert_array_equal(a, b)
    for k in p:
        np.testing.assert_array_equal(p[k], q[k])
        assert p[k].shape == (62, 12)
    np.testing.assert_allclose(p["calendar"].sum(1), p["annual"].sum(1))
    np.testing.assert_allclose(p["half"], (p["annual"] + p["repeat_tw"]) / 2)


def test_no_partial_annual_label(tmp_path):
    panel = np.ones((4, 10, 36))
    with pytest.raises(ValueError, match="closed"):
        forecast(panel, 35, tmp_path)
    panel[0, 1, 35] = np.nan
    with pytest.raises(ValueError, match="Incomplete annual"):
        forecast(panel, 36, tmp_path)


def test_reject_bad_profile():
    with pytest.raises(ValueError, match="proportions"):
        allocate(np.ones(1), np.zeros((1, 12)))
