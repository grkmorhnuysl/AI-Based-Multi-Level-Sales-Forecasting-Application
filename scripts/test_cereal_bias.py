import numpy as np
from cereal_bias import adjust


def test_bias_cap_and_distribution():
    h = np.full((1, 3, 52), 20.0)
    h[0, 1] = 40
    widths = np.array([4, 5])
    base = np.array([[10.0], [10.0], [0.0]]) * widths
    models = adjust(h, widths, base)
    np.testing.assert_allclose(models["flat"], 1.2 * base)
    np.testing.assert_allclose(models["pooled"].sum(0), 1.2 * base.sum(0))
    np.testing.assert_array_equal(models["pooled"][2], 0)


def test_stale_products_do_not_determine_uplift():
    h = np.ones((1, 2, 52))
    h[0, 1] = 999
    h[0, 1, -12:] = np.nan
    base = np.full((2, 1), 4.0)
    for pred in adjust(h, np.array([4]), base).values():
        np.testing.assert_allclose(pred, base)


def test_zero_baseline_stays_finite():
    base = np.zeros((2, 1))
    for pred in adjust(np.ones((1, 2, 52)), np.array([5]), base).values():
        np.testing.assert_array_equal(pred, base)


def test_targeted_only_increases_recent_shortfalls():
    history = np.full((1, 3, 52), 10.0)
    history[0, 0] = 20
    history[0, 2, -12:] = np.nan
    widths = np.array([4, 5])
    base = np.full((3, 1), 10.0) * widths
    output = adjust(history, widths, base)["targeted"]
    np.testing.assert_allclose(output[0], 13 * widths)
    np.testing.assert_equal(output[1:], base[1:])
