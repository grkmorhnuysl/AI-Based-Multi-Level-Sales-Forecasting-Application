"""Verify cutoff-safe RFM aggregation and fixed-origin probability transitions."""

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("xgboost")

from app.customer_rfm_hurdle import load_customer_history, roll_purchase_probabilities  # noqa: E402


def test_rfm_history_counts_distinct_invoices_and_stops_at_cutoff(tmp_path):
    path = tmp_path / "sales.csv"
    path.write_text(
        "sale_date,customer_id,invoice_no,revenue\n"
        "2020-01-05,known,1,10.2500\n"
        "2020-01-05,known,1,3.7500\n"
        "2020-02-07,known,2,8.0000\n"
        "2020-03-01,known,3,10000.0000\n"
        "2020-03-01,new,4,20.0000\n",
        encoding="utf-8",
    )
    history = load_customer_history(path, ("2020-01", "2020-02"))

    assert history.customers == ("known",)
    np.testing.assert_array_equal(history.invoices, [[1, 1]])
    np.testing.assert_array_equal(history.revenue, [[140000, 80000]])


def test_fixed_origin_hurdle_propagates_purchase_and_no_purchase_branches():
    probability, revenue = roll_purchase_probabilities(
        np.array([1]),
        np.array([[0.8, 0.4, 0.1]]),
        np.tile([100.0, 40.0], (1, 3, 1)),
        3,
    )

    np.testing.assert_allclose(probability, [[0.4, 0.38, 0.39]])
    np.testing.assert_allclose(revenue[0], [[40, 16], [38, 15.2], [39, 15.6]])
