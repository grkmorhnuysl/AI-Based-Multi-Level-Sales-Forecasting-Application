import numpy as np
import pytest
from astra_pulse import learn, design
from astra_pulse_data import RADIX, diagnostic, signals, status


def test_thresholds_and_store_alignment():
    history = [(np.array([1, 2, RADIX + 1]), np.array([5, 8, 6]))] * 4 + [
        (np.array([9]), np.array([2]))
    ] * 8
    current = np.array([1, 2, 3, RADIX + 1]), np.array([10, 15, 50, 12])
    row = next(signals(history + [current], 2))
    np.testing.assert_allclose(row[0], [10 / 75, 5 / 75, 25 / 75, 0.5])
    np.testing.assert_allclose(row[1], [1, 0.5, 1, 1])
    with pytest.raises(ValueError):
        status(history[1:], current)


def test_matching_and_no_future_in_store_flags():
    normal = (np.array([1, 2]), np.array([5, 5]))
    large = (np.array([1, 2]), np.array([10, 5]))
    later = (np.array([2]), np.array([5]))
    months = [normal] * 24 + [large] + [later] * 3
    r = diagnostic(months).iloc[0]
    assert r.matched == 1 and r.again_large == 0 and r.three_normal == 1
    before = list(signals(months, 1))
    months[25:] = [large] * 3
    np.testing.assert_array_equal(before[:13], list(signals(months, 1))[:13])


def test_fixed_origin(tmp_path):
    rng = np.random.default_rng(42)
    panel = rng.uniform(1, 50, (4, 50, 48))
    data = rng.random((50, 36, 4), dtype=np.float32)
    _, x, _, _, _ = design(panel[:, :, :24], data)
    assert np.isnan(x[:, 0, -4:]).all()
    np.testing.assert_array_equal(x[:, 1:, -4:], data[:, :11])
    a, p, _ = learn(panel, data, 36, tmp_path)
    data[:, 24:] = 1e8
    panel[:, :, 36:] = np.nan
    b, q, _ = learn(panel, data, 36, tmp_path)
    np.testing.assert_array_equal(a, b)
    for k in p:
        np.testing.assert_array_equal(p[k], q[k])
