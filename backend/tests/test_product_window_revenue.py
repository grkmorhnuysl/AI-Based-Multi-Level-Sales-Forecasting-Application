from datetime import date

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("xgboost")

from app.product_window_revenue import ProductWindows, apply_candidate, choose_candidate  # noqa: E402


def test_forecast_features_do_not_use_sales_on_or_after_origin():
    cutoff = 500
    original = np.tile(np.arange(550, dtype=np.int64), (2, 1))
    changed = original.copy()
    changed[:, cutoff:] += 2_000_000
    first = date(2009, 12, 1)
    baseline = ProductWindows(first, original, original, original)
    altered = ProductWindows(first, changed, changed, changed)

    for before, after in zip(
        baseline.features(cutoff, cutoff + 30), altered.features(cutoff, cutoff + 30), strict=True
    ):
        np.testing.assert_array_equal(before, after)
    assert not np.array_equal(
        baseline.actual(cutoff, cutoff + 30), altered.actual(cutoff, cutoff + 30)
    )


def test_selection_calibration_is_reused_on_control():
    selection, control = ["2011-01"], ["2011-02"]
    predictions = {
        "2011-01": {"candidate": np.array([20, 30])},
        "2011-02": {"candidate": np.array([35, 5])},
    }
    choice = choose_candidate(predictions, selection, np.array([[40, 60]]), np.array([[10, 10]]))

    assert choice == ("candidate", 1, False, 2)
    np.testing.assert_array_equal(
        apply_candidate(predictions, control, np.array([[10, 60]]), choice), [[70, 10]]
    )
