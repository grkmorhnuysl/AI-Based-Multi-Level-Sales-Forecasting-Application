"""Specific regressions for point-in-time open-order state reconstruction."""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from open_order_revenue import evaluate, open_orders, read_events


def test_open_orders_uses_last_known_state_before_local_cutoff(tmp_path):
    source = tmp_path / "orders.csv"
    source.write_text(
        "order_line_id,product_id,recorded_at,expected_invoice_month,open_quantity,open_revenue_gbp\n"
        "a,001,2011-07-01T08:00:00Z,2011-07,4,80\n"
        "a,001,2011-07-07T22:59:59Z,2011-07,2,40\n"
        "a,001,2011-07-07T23:00:00Z,2011-07,0,0\n"
        "b,001,2011-07-01T08:00:00Z,2011-07,3,60\n"
        "b,001,2011-07-06T08:00:00Z,2011-08,3,60\n"
        "c,001,2011-07-01T08:00:00Z,2011-07,2,40\n"
        "c,001,2011-07-06T08:00:00Z,2011-07,0,0\n",
        encoding="utf-8",
    )
    snapshot = open_orders(read_events(source), "2011-07", ["001", "002"])

    assert snapshot.loc["001"].to_dict() == {"quantity": 2, "value": 40, "lines": 1}
    assert snapshot.loc["002"].eq(0).all()


def test_open_order_backtest_scores_same_rows_for_both_models(tmp_path):
    months = ["2011-02", "2011-03", "2011-04", "2011-05", "2011-06"]
    events = tmp_path / "events.csv"
    coverage = tmp_path / "coverage.csv"
    source = tmp_path / "forecast.csv"
    output = tmp_path / "scored.csv"
    forecasts = []
    orders = []
    for month in months:
        for line in range(8):
            product = f"{line:03d}"
            amount = 10 + 5 * line
            forecasts.append((month, product, 7, 20, 40 + amount, 55))
            orders.append(
                (month + "-" + product, product, month + "-06T12:00:00Z", month, 3, amount)
            )
    pd.DataFrame(
        forecasts, columns=["month", "product", "observed_days", "observed", "actual", "forecast"]
    ).to_csv(source, index=False)
    pd.DataFrame(
        orders,
        columns=[
            "order_line_id",
            "product_id",
            "recorded_at",
            "expected_invoice_month",
            "open_quantity",
            "open_revenue_gbp",
        ],
    ).to_csv(events, index=False)
    pd.DataFrame({"month": months, "complete": "true"}).to_csv(coverage, index=False)

    evaluate(source, events, coverage, output)

    result = pd.read_csv(output)
    assert len(result) == 40
    assert (
        result.dropna(subset=["with_orders", "without_orders"]).month.unique().tolist()
        == months[-2:]
    )
    assert result.loc[result.month.eq(months[-1]), "open_order_gbp"].tolist() == [
        10 + 5 * i for i in range(8)
    ]
