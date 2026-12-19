"""Specific regressions for point-in-time open-order state reconstruction."""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from open_order_revenue import choose_order_increment, evaluate, open_orders, read_events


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


def test_month_start_excludes_events_at_local_midnight_and_later(tmp_path):
    source = tmp_path / "orders.csv"
    source.write_text(
        "order_line_id,product_id,recorded_at,expected_invoice_month,open_quantity,open_revenue_gbp\n"
        "a,001,2011-06-30T22:59:59Z,2011-07,4,80\n"
        "a,001,2011-06-30T23:00:00Z,2011-07,0,0\n"
        "b,001,2011-07-01T08:00:00Z,2011-07,3,60\n",
        encoding="utf-8",
    )
    events = read_events(source)
    assert open_orders(events, "2011-07", ["001"], issue_day=0).loc["001", "value"] == 80
    assert open_orders(events, "2011-07", ["001"]).loc["001", "value"] == 60


@pytest.mark.parametrize(
    "mode", ["month_start_split", "month_start_panel", "month_start_partial", "day_seven"]
)
def test_open_order_backtest_scores_same_rows_for_both_models(tmp_path, capsys, mode):
    issue_day = 7 if mode == "day_seven" else 0
    months = ["2011-02", "2011-03", "2011-04", "2011-05", "2011-06"]
    events = tmp_path / "events.csv"
    coverage = tmp_path / "coverage.csv"
    source = tmp_path / "forecast.csv"
    output = tmp_path / "scored.csv"
    options = {"issue_day": issue_day}
    forecasts = []
    orders = []
    for month in months:
        for line in range(8):
            product = f"{line:03d}"
            amount = 10 + 5 * line
            forecasts.append((month, product, issue_day, 20 if issue_day else 0, 40 + amount, 55))
            recorded_at = pd.Timestamp(month + "-01", tz="UTC") + pd.Timedelta(
                days=5 if issue_day else -1
            )
            orders.append(
                (month + "-" + product, product, recorded_at.isoformat(), month, 3, amount)
            )
    panel = pd.DataFrame(
        forecasts, columns=["month", "product", "observed_days", "observed", "actual", "forecast"]
    )
    if mode == "month_start_split":
        month_start_control = tmp_path / "control.csv"
        exports = panel[["month", "product"]].assign(
            actual_units=panel.actual * 10_000, forecast_units=panel.forecast * 10_000
        )
        exports.loc[exports.month.ne(months[-1])].to_csv(source, index=False)
        exports.loc[exports.month.eq(months[-1])].to_csv(month_start_control, index=False)
        options["month_start_control"] = month_start_control
    elif mode in ("month_start_panel", "month_start_partial"):
        panel[["month", "product"]].assign(
            actual_units=panel.actual * 10_000, returns_units=panel.forecast * 10_000
        ).to_csv(source, index=False)
        options.update(month_start_units=True, source_column="returns_units")
    else:
        panel.to_csv(source, index=False)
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
    declared = pd.DataFrame({"month": months, "complete": "true"})
    declared.to_csv(coverage, index=False)
    if issue_day == 0:
        with pytest.raises(ValueError, match="explicit issue_day"):
            evaluate(
                source,
                events,
                coverage,
                output,
                **options,
            )
        declared.assign(issue_day=7).to_csv(coverage, index=False)
        with pytest.raises(ValueError, match="complete coverage at every issue date"):
            evaluate(
                source,
                events,
                coverage,
                output,
                **options,
            )
        if mode == "month_start_partial":
            options["order_increment"] = True
            confirmed = panel.loc[panel["product"].lt("004"), ["month", "product"]]
            confirmed.rename(columns={"product": "product_id"}).assign(
                issue_day=0, complete="true"
            ).to_csv(coverage, index=False)
        else:
            pd.concat([declared.assign(issue_day=0), declared.assign(issue_day=7)]).to_csv(
                coverage, index=False
            )

    evaluate(
        source,
        events,
        coverage,
        output,
        **options,
    )

    result = pd.read_csv(output)
    assert len(result) == 40
    assert (
        result.dropna(subset=["with_orders", "without_orders"]).month.unique().tolist()
        == months[-2:]
    )
    control = result.loc[result.month.eq(months[-1])]
    covered_rows = 4 if mode == "month_start_partial" else 8
    assert control.loc[control.order_covered, "open_order_gbp"].tolist() == [
        10 + 5 * i for i in range(covered_rows)
    ]
    assert result.observed.eq(20 if issue_day else 0).all()
    assert result.forecast.tolist() == panel.forecast.tolist()
    assert result.actual.tolist() == panel.actual.tolist()
    report = capsys.readouterr().out
    assert f"control top100 rows 8 rows with open orders {covered_rows}" in report
    assert f"control top481 rows 8 rows with open orders {covered_rows}" in report
    if mode == "month_start_partial":
        fallback = control.loc[~control.order_covered]
        assert fallback.open_order_gbp.isna().all()
        assert fallback.with_orders.equals(fallback.forecast)
        assert fallback.without_orders.equals(fallback.forecast)
        assert fallback.order_increment.equals(fallback.forecast)


def test_month_start_increment_uses_robust_selection_and_ignores_control_actuals():
    rows = pd.DataFrame(
        [
            (month, product, 0.0, baseline, observed, baseline, observed)
            for month in ["2011-03", "2011-04", "2011-05", "2011-06"]
            for product, baseline, observed in [("A", 60.0, 50.0), ("B", 40.0, 50.0)]
        ],
        columns=[
            "month",
            "product",
            "observed",
            "forecast",
            "actual",
            "without_orders",
            "with_orders",
        ],
    )
    selected = choose_order_increment(rows, require_robust=True)
    assert selected.tolist() == [50.0] * len(rows)
    modified_control = rows.copy()
    modified_control.loc[modified_control.month.eq("2011-06"), "actual"] = 1000.0
    pd.testing.assert_series_equal(
        choose_order_increment(modified_control, require_robust=True), selected
    )

    # A single good selection month cannot justify turning on the adjustment.
    rows.loc[rows.month.isin(["2011-04", "2011-05"]), "with_orders"] = rows.without_orders
    assert choose_order_increment(rows, require_robust=True).tolist() == rows.forecast.tolist()
