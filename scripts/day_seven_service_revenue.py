"""Forecast manual and postage line items from the rest of the order book."""

import argparse
from pathlib import Path

import pandas as pd


def evaluate(sales_path, source):
    original = pd.read_csv(
        sales_path,
        usecols=["sale_date", "product_id", "description", "revenue"],
        dtype={"product_id": str},
    )
    original = original.assign(
        month=original.sale_date.str[:7], day=original.sale_date.str[8:10].astype(int)
    )
    frozen = original[original.month.lt("2010-12")]
    names = frozen.groupby("product_id").description.first().str.strip().str.upper()
    service = names.index[names.isin(["MANUAL", "DOTCOM POSTAGE", "POSTAGE"])]
    rows = pd.read_csv(source, dtype={"product": str})
    selected = rows["product"].isin(service)
    original = original[original.product_id.isin(rows["product"])]
    remaining = (
        original.loc[original.day.gt(7)]
        .groupby(["month", "product_id"])
        .revenue.sum()
        .unstack(fill_value=0)
    )
    weights = {}
    for month, group in rows.groupby("month"):
        past = remaining.loc[remaining.index < month]
        service_parts = group[group["product"].isin(service)].set_index("product")
        if service_parts.empty:
            continue
        other = group[~group["product"].isin(service)]
        current_merchandise = (other.d4_q0_alloc - other.observed).sum()
        for window in (3, 6, 12):
            subset = past.tail(window)
            flow = subset.drop(columns=service, errors="ignore").sum(axis=1)
            fees = subset.reindex(columns=service_parts.index, fill_value=0)
            ratio = fees.sum(axis=0) / flow.sum()
            estimated = ratio * current_merchandise
            last_year = str(pd.Period(month) - 12)
            if last_year in past.index:
                old = past.loc[last_year]
                old_volume = old.drop(labels=service, errors="ignore").sum()
                if old_volume > 0:
                    old_ratio = (
                        old.reindex(service_parts.index, fill_value=0) / old_volume
                    )
                    season = (old_ratio + ratio) * current_merchandise / 2
                else:
                    season = estimated
            else:
                season = estimated
            total = service_parts.observed + (estimated + season) / 2
            for alpha in (0.5, 1):
                selector = group.index[group["product"].isin(service)]
                replacement = service_parts.d4_q0_alloc * (1 - alpha) + total * alpha
                weights.setdefault((window, alpha), rows.d4_q0_alloc.copy()).loc[
                    selector
                ] = group.loc[selector, "product"].map(replacement)
    selection = rows.month.le("2011-05")
    for key, forecast in weights.items():
        error = forecast - rows.actual
        print(
            key,
            *[
                (
                    100 * error[mask].abs().sum() / rows.actual[mask].sum(),
                    100 * error[mask].sum() / rows.actual[mask].sum(),
                    error[mask & selected].abs().sum(),
                )
                for mask in (selection, ~selection)
            ],
        )
    print(
        "baseline control service MAE total",
        (rows.d4_q0_alloc - rows.actual)[~selection & selected].abs().sum(),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sales_path", type=Path)
    parser.add_argument("source", type=Path)
    evaluate(**vars(parser.parse_args()))
