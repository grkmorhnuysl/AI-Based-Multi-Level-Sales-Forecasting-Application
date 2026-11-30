"""Check that related products provide only sales observed before the forecast."""

import sys
from datetime import date
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("xgboost")
pytest.importorskip("catboost")

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from month_start_peer_revenue import CatalogWindows, variant_neighbors  # noqa: E402

from app.product_window_revenue import ProductWindows  # noqa: E402


def test_peer_features_ignore_future_sales_and_stock_movements():
    first = date(2009, 12, 1)
    start, end = 525, 555
    revenue = np.arange(3 * 600, dtype=np.int64).reshape(3, 600) * 10000
    future_revenue = revenue.copy()
    future_revenue[:, start:] *= 100
    stock = np.zeros((3, 600, 4))
    future_stock = stock.copy()
    future_stock[:, start:, 0] = 5000
    graph = variant_neighbors(["001A", "001B", "002"])
    np.testing.assert_array_equal(graph.toarray(), [[0, 1, 0], [1, 0, 0], [0, 0, 0]])

    before = CatalogWindows(ProductWindows(first, revenue, revenue, revenue), stock, (graph,))
    after = CatalogWindows(
        ProductWindows(first, future_revenue, future_revenue, future_revenue),
        future_stock,
        (graph,),
    )

    for original, changed in zip(before.frame(start, end), after.frame(start, end), strict=True):
        np.testing.assert_array_equal(original, changed)
