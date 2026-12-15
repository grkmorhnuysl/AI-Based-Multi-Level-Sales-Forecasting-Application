import numpy as np
from astra_risk import bands, combine, learn


def test_segment_thresholds():
    assert bands(np.array([0, 0.499, 0.5, 0.899, 0.9, 1])).tolist() == [
        0,
        0,
        1,
        1,
        2,
        2,
    ]


def test_feasible_convex_pool():
    rng = np.random.default_rng(42)
    x = rng.uniform(0, 100, (12, 12, 3))
    group = bands(rng.random((12, 12)))
    y = x[:, :, 1] * 0.75 + x[:, :, 2] * 0.25
    for n in (1, 3):
        weights, status = learn(y, x, group, n)
        assert not status["fallback"]
        assert np.min(weights) >= 0
        np.testing.assert_allclose(weights.sum(1), 1)
        error = combine(x, group, weights) - y
        baseline = x[:, :, 0] - y
        assert abs(error).sum() < abs(baseline).sum()
        assert abs(error.sum()) <= abs(baseline.sum()) + 1e-6
        assert np.linalg.norm(error) <= np.linalg.norm(baseline) + 1e-6


def test_missing_segment_and_identical_models():
    y = np.ones((8, 12))
    x = np.repeat(y[:, :, None], 3, axis=2)
    g = np.zeros_like(y, dtype=int)
    weights, _ = learn(y, x, g)
    np.testing.assert_array_equal(combine(x, g, weights), y)
