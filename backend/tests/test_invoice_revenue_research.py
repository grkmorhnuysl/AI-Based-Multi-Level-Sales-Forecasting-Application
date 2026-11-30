import numpy as np

from app.invoice_revenue_research import (
    InvoicePanel,
    compare_medians,
    describe_spikes,
    invoice_panels,
    separate_invoice_forecasts,
)


def test_invoice_groups_multiple_lines_and_preserves_both_scopes(tmp_path):
    data = tmp_path / "invoices.csv"
    data.write_text(
        "sale_date,product_id,customer_id,invoice_no,revenue\n"
        "2011-01-01,P,C,1,10\n"
        "2011-01-01,P,C,1,20\n"
        "2011-01-01,Q,C,1,5\n"
        "2011-01-02,P,,2,40\n",
        encoding="utf-8",
    )
    panels = invoice_panels(data, {"product": ("P",), "customer": ("C",)}, ["2011-01"])

    product, customer = panels["product"], panels["customer"]
    assert product.count.item() == 2
    assert product.revenue.item() == 700000
    assert product.largest.item() == 400000
    assert customer.count.item() == 1
    assert customer.revenue.item() == customer.largest.item() == 350000


def test_held_out_order_count_and_invoice_size_do_not_change_predictions():
    revenue = np.array([[10000, 50000, 0, 10000, 50000, 10000, 30000]])
    count = np.array([[1, 2, 0, 1, 2, 1, 1]])
    smallest = InvoicePanel(count, revenue, revenue)
    changed_revenue = revenue.copy()
    changed_count = count.copy()
    changed_revenue[:, -1] = 5000000
    changed_count[:, -1] = 50
    changed = InvoicePanel(changed_count, changed_revenue, changed_revenue)

    training = revenue[:, :-1] / 10000
    expected = compare_medians(training, smallest, [0], 6)
    actual = compare_medians(training, changed, [0], 6)
    for method in expected:
        np.testing.assert_array_equal(expected[method], actual[method])


def test_spike_attribution_separates_order_count_and_order_size():
    revenue = np.array([[100, 100, 300], [100, 100, 300]])
    count = np.array([[1, 1, 3], [1, 1, 1]])
    largest = np.array([[100, 100, 100], [100, 100, 300]])

    result = describe_spikes(InvoicePanel(count, revenue, largest), [0, 1], 2, 1)

    assert result["spike_months"] == 2
    assert result["spike_months_mostly_count_effect"] == 1
    assert result["spike_months_invoice_at_least_half"] == 1
    assert result["spike_revenue_share"] == 1


def test_separate_forecasts_use_closed_counts_and_ignore_one_historic_high_ticket():
    count = np.array([[4] + [2] * 11 + [900]])
    revenue = count * 10000
    revenue[0, 3] = 2220000
    panel = InvoicePanel(count, revenue, revenue)
    forecast = separate_invoice_forecasts(panel, [0], 12, 2)

    np.testing.assert_array_equal(forecast["order_frequency_x_ticket"], [[2, 2]])
    np.testing.assert_array_equal(forecast["seasonal_order_frequency_x_ticket"], [[2.5, 2]])
