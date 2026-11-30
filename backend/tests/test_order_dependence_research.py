import numpy as np

from app.order_dependence_research import fitted_and_oracle, forecast


def test_paired_and_independent_marks_do_not_share_the_same_support():
    history = np.array([[[1, 1, 10000], [1, 3, 90000]]])
    paired, independent, _ = forecast(history, 1)

    np.testing.assert_array_equal(paired, [[9.0]])
    np.testing.assert_array_equal(independent, [[3.0]])


def test_future_marks_change_the_oracle_only_and_reconstruct_revenue():
    months = tuple(f"2010-{i:02}" for i in range(1, 13)) + ("2011-01", "2011-02")
    panel = np.tile([3, 24, 960000], (1, 14, 1))
    first = fitted_and_oracle("product", ("a",), months, panel, 12, 2)
    panel[0, 12:] = [[0, 0, 0], [10, 100, 1400000]]
    later = fitted_and_oracle("product", ("a",), months, panel, 12, 2)

    for name in first["forecast"]:
        # With one series, actual equals prediction minus signed error.
        assert first["forecast"][name]["step"][1]["wape_percent"] == 0
        assert later["forecast"][name]["step"][1]["mae"] == 96
    assert (
        later["future_information_diagnostic"][
            "actual_invoice_count_and_units_per_invoice_and_value_per_unit"
        ]["wape_percent"]
        == 0
    )
