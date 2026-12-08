from datetime import date

from app.day21_revenue import predict


def test_forecast_keeps_realized_sales_and_excludes_future_and_other_products():
    month = date(2011, 11, 1)
    baseline = {"A": 300_000, "B": 300_000}
    history = [(date(2011, 11, 7), "A", 100_000), (date(2011, 11, 21), "B", 20_000)]
    forecast = predict(month, baseline, history)
    assert forecast == predict(
        month,
        baseline,
        [*history, (date(2011, 11, 22), "A", 9_990_000), (month, "C", 9_990_000)],
    )
    assert [row["observed_units"] for row in forecast] == [100_000, 20_000]
    assert all(
        row["forecast_units"] == row["observed_units"] + row["remaining_forecast_units"]
        and row["remaining_forecast_units"] > 0
        for row in forecast
    )
