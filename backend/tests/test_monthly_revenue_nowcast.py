"""Verify that the monthly update excludes transactions after the issue date."""

import sys
from datetime import date
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("xgboost")

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from monthly_revenue_nowcast import predict  # noqa: E402

from app.product_window_revenue import ProductWindows  # noqa: E402


def test_day_21_sales_are_included_and_later_sales_are_ignored():
    first = date(2020, 1, 1)
    issue = (date(2020, 5, 22) - first).days
    original = np.ones((2, 160), dtype=np.int64) * 100_000
    original[0, issue - 1] = 900_000
    changed = original.copy()
    changed[:, issue:] *= 10_000
    available = original[:, :issue]
    baseline = np.array([5_000_000, 2_000_000])

    observed, remaining, previous = predict(
        ProductWindows(first, original, original, original), "2020-05", baseline
    )
    np.testing.assert_array_equal(observed, [2_900_000, 2_100_000])
    assert np.all(remaining > 0)
    for sales in (changed, available):
        windows = ProductWindows(first, sales, sales, sales)
        for left, right in zip(
            (observed, remaining, previous), predict(windows, "2020-05", baseline), strict=True
        ):
            np.testing.assert_array_equal(left, right)
