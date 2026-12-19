"""Estimate postage and manual entries separately from merchandise at month start."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from month_start_calibration import KEYS, score
from month_start_product_mix import SELECTION_END
from scipy.optimize import nnls

FEES = ("DOT", "POST", "M")


def load_history(sales_path, products):
    sales = pd.read_csv(
        sales_path,
        usecols=["sale_date", "product_id", "revenue", "country", "customer_id"],
        dtype={"product_id": str, "customer_id": str},
    )
    sales = sales.loc[sales.product_id.isin(products)].assign(month=lambda s: s.sale_date.str[:7])
    fee_sales = sales.loc[sales.product_id.isin(FEES)]
    fees = fee_sales.groupby(["month", "product_id"]).revenue.sum().unstack(fill_value=0)
    other = sales.loc[~sales.product_id.isin(FEES)].copy()
    other["channel"] = np.select(
        [other.customer_id.isna(), other.country.eq("United Kingdom")],
        ["unidentified", "domestic"],
        default="other",
    )
    flows = other.groupby(["month", "channel"]).revenue.sum().unstack(fill_value=0)
    fees = fees.reindex(index=flows.index, columns=FEES, fill_value=0)
    return fees, flows


def models(fees, flow, month, forecast_total):
    fee_history = fees.loc[fees.index < month].tail(12)
    flow_history = flow.loc[fee_history.index]
    total = flow_history.sum(axis=1)
    recent = flow_history.tail(3).sum(axis=0)
    recent_share = recent / recent.sum()
    projected = recent_share * forecast_total
    expected = []
    for product in FEES:
        amounts = fee_history[product]
        previous_year = str(pd.Period(month) - 12)
        short_ratio = amounts.tail(3).sum() / total.tail(3).sum()
        seasonal_ratio = (
            amounts.loc[previous_year] / total.loc[previous_year]
            if previous_year in amounts.index
            else short_ratio
        )
        # Shrink each channel's nonnegative fee coefficient toward the recent overall rate.
        size = max(1, total.mean())
        design = np.vstack([flow_history.to_numpy() / size, np.eye(flow_history.shape[1])])
        response = np.r_[amounts.to_numpy() / size, np.full(flow_history.shape[1], short_ratio)]
        coefficients, _ = nnls(design, response)
        expected.append(
            (
                amounts.tail(3).median(),
                projected.to_numpy() @ coefficients,
                forecast_total * (short_ratio + seasonal_ratio) / 2,
            )
        )
    return pd.DataFrame(expected, index=FEES, columns=["median", "channels", "seasonal"]) * 10_000


def forecasts(rows, fees, flow, options):
    result = {option: rows.returns_units.copy() for option in options}
    for month, group in rows.groupby("month", sort=True):
        anchor = group.returns_units
        budget = anchor.sum()
        merchandise = group.loc[~group["product"].isin(FEES), "returns_units"].sum() / 10_000
        proposed = models(fees, flow, month, merchandise)
        for (method, include_manual, weight), forecast in result.items():
            scope = FEES if include_manual else FEES[:2]
            selected = group["product"].isin(scope)
            affected = anchor.loc[selected]
            target = group.loc[selected, "product"].map(proposed[method])
            adjusted = affected * (1 - weight) + target * weight
            untouched_fee = group["product"].isin(FEES) & ~selected
            other = group.index[~group["product"].isin(FEES)]
            remaining = budget - adjusted.sum() - anchor.loc[untouched_fee].sum()
            if remaining >= 0 and anchor.loc[other].sum() > 0:
                forecast.loc[affected.index] = adjusted
                forecast.loc[other] = anchor.loc[other] * remaining / anchor.loc[other].sum()
    return result


def evaluate(source, sales, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    if rows.empty or rows.duplicated(KEYS).any():
        raise ValueError("Expected unique product-month rows")
    fees, flow = load_history(sales, rows["product"].unique())
    options = [
        (name, include_manual, weight)
        for name in ("median", "channels", "seasonal")
        for include_manual in (False, True)
        for weight in (0.5, 1)
    ]
    selection = rows.month.le(SELECTION_END)
    early = rows.loc[selection]
    baseline = (early.returns_units - early.actual_units).abs()
    predictions = forecasts(early, fees, flow, options)
    chosen = None
    best_gain = 0
    for option, prediction in predictions.items():
        gain = baseline - (prediction - early.actual_units).abs()
        robust = gain.sum() > max(0, gain.groupby(early.month).sum().max())
        wape, _ = score(early.actual_units, prediction)
        print(f"selection {option}: WAPE {wape:.4f}, robust {robust}")
        if robust and gain.sum() > best_gain:
            best_gain, chosen = gain.sum(), option
    print(f"Selected on earlier months: {chosen}")
    test = rows.loc[~selection]
    historical = forecasts(test, fees, flow, [chosen])[chosen] if chosen else test.returns_units
    for name, prediction in (("reference", test.returns_units), ("selected", historical)):
        wape, bias = score(test.actual_units, prediction)
        print(f"historical {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
    rows["service_units"] = pd.concat([predictions.get(chosen, early.returns_units), historical])
    rows[[*KEYS, "actual_units", "returns_units", "service_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
