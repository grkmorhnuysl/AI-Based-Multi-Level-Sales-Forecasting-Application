import numpy as np
from astra_volume import predict, price


def test_volume_cut_and_zero_units(tmp_path):
    panel = np.random.default_rng(42).uniform(1, 20, (4, 60, 48))
    panel[2, 0, 24:36] = 0
    panel[2, 1, 33:36] = 0
    m, p, _ = predict(panel, 36, tmp_path / "a.ubj")
    assert not m[0] and m[1]
    assert p["price12"][0] == p["price3"][0]
    panel[:, :, 36:] = np.nan
    n, q, _ = predict(panel, 36, tmp_path / "b.ubj")
    np.testing.assert_array_equal(m, n)
    for k in p:
        np.testing.assert_array_equal(p[k], q[k])


def test_bottle_weighted_price():
    h = np.ones((4, 1, 3))
    h[0, 0] = [20, 99, 40]
    h[2, 0] = [1, 0, 4]
    assert price(h, 3)[0] == 12


def test_oracle_minimum_includes_zero_profile():
    from astra_volume_check import profile_floor

    y = np.array([[4.0, 7.0, 0.0], [2.0, 3.0, 1.0]])
    p = np.array([[1.0, 2.0, 0.0], [0.0, 0.0, 0.0]])
    assert profile_floor(y, p) == 6.5


def test_offset_windows():
    from astra_offset import CUTS

    assert len(CUTS) == 9
    assert max(CUTS) + 12 <= 108
    assert all(c % 12 in (3, 6, 9) for c in CUTS)
