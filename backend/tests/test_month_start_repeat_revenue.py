"""Protect the forecast cutoff when constructing buyer and pair features."""

import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
pytest.importorskip("xgboost")

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from month_start_repeat_revenue import BuyerHistory  # noqa: E402


def test_orders_from_forecast_month_do_not_change_buyer_features():
    columns = ["customer_id", "sku", "day", "revenue"]
    sales = pd.DataFrame(
        [("a", 0, 150, 120000), ("a", 0, 191, 400000), ("b", 1, 190, 80000)], columns=columns
    )
    new_sales = pd.DataFrame(
        [("a", 0, 200, 80000000), ("a", 1, 212, 67000000), ("c", 1, 200, 74000000)],
        columns=columns,
    )
    before = BuyerHistory(sales, 2, 250)
    after = BuyerHistory(pd.concat([sales, new_sales], ignore_index=True), 2, 250)

    old_index, old_signals, old_sample = before.sample(200, 230)
    new_index, new_signals, new_sample = after.sample(200, 230)

    np.testing.assert_array_equal(old_signals, new_signals)
    np.testing.assert_array_equal(old_sample.products, new_sample.products)
    np.testing.assert_array_equal(old_sample.features, new_sample.features)
    np.testing.assert_array_equal(old_sample.scale, new_sample.scale)
    assert not np.array_equal(
        before.pairs.value(200, 230)[old_index], after.pairs.value(200, 230)[new_index]
    )
