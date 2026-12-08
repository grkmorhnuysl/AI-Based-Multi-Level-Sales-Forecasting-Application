"""Test whether unusually large first-week purchases change remaining product revenue."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from day_seven_allocation_audit import metrics, prepare

PAIR = ["customer_id", "product_id"]
WEIGHTS = (0, 0.25, 0.5, 1)


def purchase_panel(path):
    lines = pd.read_csv(
        path, usecols=[*PAIR, "sale_date", "revenue"], dtype=dict.fromkeys(PAIR, str),
        parse_dates=["sale_date"],
    ).dropna(subset=PAIR)
    lines["month"] = lines.sale_date.dt.strftime("%Y-%m")
    lines["early"] = lines.revenue.where(lines.sale_date.dt.day <= 7, 0)
    lines["late"] = lines.revenue - lines.early
    return lines.groupby(["month", *PAIR], as_index=False)[["early", "late"]].sum()


def signal(panel, month, products):
    recent_start = str(pd.Period(month) - 12)
    prior = panel.loc[panel.month.ge(recent_start) & panel.month.lt(month)]
    early = prior.loc[prior.early.gt(0)]
    reference = early.groupby(PAIR).early.agg(["median", "size"])
    reference = reference.loc[reference["size"].ge(2)].rename(columns={"median": "typical"})
    # Use the first week's revenue only for the current month.
    current = panel.loc[panel.month.eq(month) & panel.early.gt(0), [*PAIR, "early"]]
    examples = early.join(reference, on=PAIR, how="inner")
    examples["large"] = examples.early >= 2 * examples.typical
    examples["repeat"] = examples["size"] >= 4
    # Estimate late revenue per pound of typical first-week sales in each group.
    grouped = examples.groupby(["repeat", "large"])[["late", "typical"]].sum()
    rates = (grouped.late / grouped.typical).unstack(fill_value=np.nan)
    if not {False, True}.issubset(rates.columns):
        return np.zeros(len(products))
    delta = (rates[True] - rates[False]).fillna(0)
    eligible = current.join(reference, on=PAIR, how="inner")
    large = eligible.loc[eligible.early >= 2 * eligible.typical].copy()
    large["adjustment"] = large.typical * large["size"].ge(4).map(delta).fillna(0)
    return large.groupby("product_id").adjustment.sum().reindex(products, fill_value=0).to_numpy()


def variants(rows, adjustment):
    group = rows.band.eq(0)
    remaining = rows.remaining.loc[group]
    original_total = remaining.sum()
    for weight in WEIGHTS:
        revised = (remaining + weight * adjustment[group]).clip(lower=0)
        result = rows.forecast.copy()
        if revised.sum() > 0:
            result.loc[group] = rows.observed.loc[group] + revised * original_total / revised.sum()
        yield weight, result


def run(sales, selection, control, output):
    panel = purchase_panel(sales)
    prior = pd.read_csv(selection, dtype={"product": str})
    prior = prior.loc[prior.month.between("2010-12", "2011-05")].assign(
        forecast=lambda rows: rows.d4_q0_alloc)
    held = pd.read_csv(control, dtype={"product": str})
    prior, held = prepare(prior), prepare(held)
    if prior.month.max() >= held.month.min() or set(prior["product"]) != set(held["product"]):
        raise ValueError("Expected matching product cohorts and ordered periods")
    predictions = []
    for month, rows in pd.concat([prior, held], ignore_index=True).groupby("month"):
        adjustment = signal(panel, month, rows["product"])
        result = rows[["month", "product", "actual", "observed", "forecast", "band"]].copy()
        result["buyer_adjustment"] = adjustment
        for weight, forecast in variants(rows, adjustment):
            result[f"weight_{weight}"] = forecast
        predictions.append(result)
    result = pd.concat(predictions)
    earlier = result.loc[result.month.lt(held.month.min())]
    later = result.loc[result.month.ge(held.month.min())]
    chosen = min(WEIGHTS, key=lambda w: (earlier[f"weight_{w}"] - earlier.actual).abs().sum())
    print("Selected weight:", chosen)
    for weight in WEIGHTS:
        column = f"weight_{weight}"
        print(weight, "selection WAPE/bias", metrics(earlier, earlier[column]),
              "control WAPE/bias", metrics(later, later[column]))
    result.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("sales", "selection", "control", "output"):
        parser.add_argument(field, type=Path)
    run(**vars(parser.parse_args()))
