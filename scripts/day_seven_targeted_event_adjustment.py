"""Apply the event model only to products approaching a named calendar event."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from day_seven_event_products import EVENTS, event_calendar


def matches(catalog, products, cutoff, days):
    known = catalog[catalog.sale_date.lt(cutoff)].drop_duplicates(
        "product_id", keep="last"
    )
    description = (
        known.set_index("product_id")
        .description.reindex(products)
        .fillna("")
        .str.upper()
    )
    now = event_calendar(cutoff.year)
    following = event_calendar(cutoff.year + 1)
    match = np.zeros(len(products), dtype=bool)
    for key, terms in EVENTS.items():
        event = now[key] if now[key] >= cutoff else following[key]
        if (event - cutoff).days <= days:
            match |= description.str.contains(terms, regex=True).to_numpy()
    return match


def adjust(rows, original, cols, strength):
    known = rows.observed.to_numpy()
    raw = rows.d4_q0_alloc.to_numpy() - known
    revised = rows.events_True_blend.to_numpy() - known
    factor = np.divide(revised, raw, out=np.ones(len(rows)), where=raw > 1e-8)
    remaining = rows[original].to_numpy() - known
    adjusted = remaining * (1 + strength * np.where(rows[cols], factor - 1, 0))
    months = pd.factorize(rows.month)[0]
    before = np.bincount(months, weights=remaining)
    after = np.bincount(months, weights=adjusted)
    return known + adjusted * (before / after)[months]


def evaluate(sales_path, source, anchor, output):
    rows = pd.read_csv(source, dtype={"product": str})
    catalog = pd.read_csv(
        sales_path,
        usecols=["product_id", "sale_date", "description"],
        dtype={"product_id": str},
        parse_dates=["sale_date"],
    )
    catalog = catalog[catalog.product_id.isin(rows["product"])].sort_values(
        "sale_date", kind="stable"
    )
    options = {f"within{n}": n for n in (30, 60, 90)}
    dates = rows.groupby("month")
    for month, group in dates:
        cutoff = pd.Timestamp(month + "-08")
        for key, days in options.items():
            rows.loc[group.index, key] = matches(
                catalog, group["product"], cutoff, days
            )
    selection = rows[rows.month.le("2011-05")]
    chosen = min(
        [(key, strength) for key in options for strength in (0.5, 1)],
        key=lambda value: abs(
            adjust(selection, "d4_q0_alloc", *value) - selection.actual
        ).sum(),
    )
    base = pd.read_csv(anchor, dtype={"product": str}).rename(
        columns={"forecast": "anchor"}
    )
    keys = ["month", "product"]
    control = rows[rows.month.gt("2011-05")].merge(
        base[keys + ["anchor"]], on=keys, validate="one_to_one"
    )
    control["forecast"] = adjust(control, "anchor", *chosen)
    control.to_csv(output, index=False, mode="x")
    print("chosen", chosen, "affected", int(control[chosen[0]].sum()))
    for name in ("anchor", "forecast"):
        error = control[name] - control.actual
        print(
            name,
            "WAPE",
            100 * error.abs().sum() / control.actual.sum(),
            "bias",
            100 * error.sum() / control.actual.sum(),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "source", "anchor", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
