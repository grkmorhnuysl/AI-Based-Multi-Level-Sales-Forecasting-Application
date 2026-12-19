"""Explore zero-shot weekly product forecasts at the beginning of the month."""

import argparse
from pathlib import Path

import pandas as pd
from day_seven_chronos_bolt import load_model, observed_unit_price, weekly_prediction
from month_start_calibration import KEYS, score
from month_start_product_mix import SELECTION_END
from product_month_start_revenue import load_sales


def generate(rows, sales_path, model):
    products = rows["product"].unique()
    dates = pd.date_range("2009-12-01", pd.Period(rows.month.max()).end_time.normalize())
    sales = load_sales(sales_path, products, dates)
    session = load_model(model)
    for month, group in rows.groupby("month", sort=True):
        issue = pd.Timestamp(month)
        cut = dates.get_loc(issue)
        price = observed_unit_price(sales["revenue"], sales["quantity"], cut, 84)
        budget = group.returns_units.sum()
        for kind in ("revenue", "quantity"):
            estimates = weekly_prediction(session, sales[kind][:, :cut], issue.days_in_month)
            if kind == "quantity":
                estimates *= price[:, None]
            for q, column in ((50, 4), (70, 6)):
                expected = estimates[:, column].astype("float64")
                if expected.sum() <= 0:
                    raise ValueError("Expected positive total demand")
                rows.loc[group.index, f"{kind}_{q}"] = expected * (budget / expected.sum())
        print(f"Forecasted {month}", flush=True)


def evaluate(source, sales, model, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    if (
        rows.empty
        or rows.duplicated(KEYS).any()
        or not rows.groupby("month").size().eq(rows["product"].nunique()).all()
    ):
        raise ValueError("Expected the same product cohort every month")
    generate(rows, sales, model)
    selection = rows.month.le(SELECTION_END)
    early = rows.loc[selection]
    reference = (early.actual_units - early.returns_units).abs()
    chosen = None
    best_gain = 0
    best = rows.returns_units.copy()
    for column in ("revenue_50", "revenue_70", "quantity_50", "quantity_70"):
        for weight in (0.25, 0.5):
            forecast = rows.returns_units * (1 - weight) + rows[column] * weight
            gain = reference - (forecast.loc[selection] - early.actual_units).abs()
            biggest_month = gain.groupby(early.month).sum().max()
            robust = gain.sum() > max(0, biggest_month)
            wape, _ = score(early.actual_units, forecast.loc[selection])
            print(f"selection {column} {weight}: WAPE {wape:.4f}, robust {robust}")
            if robust and gain.sum() > best_gain:
                chosen, best, best_gain = (column, weight), forecast, gain.sum()
    print(f"Selected on earlier months: {chosen}")
    control = rows.loc[~selection]
    for name, forecast in (
        ("reference", control.returns_units),
        ("selected", best.loc[~selection]),
    ):
        wape, bias = score(control.actual_units, forecast)
        print(f"historical {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
    rows["chronos_units"] = best
    rows[[*KEYS, "actual_units", "returns_units", "chronos_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "model", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
