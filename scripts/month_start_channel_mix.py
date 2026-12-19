"""Test whether separately forecasting customer channels improves SKU allocation."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from month_start_calibration import KEYS, score
from month_start_product_mix import SELECTION_END
from month_start_shipment_transfer import generate


def channel_arrays(sales, dates, products):
    daily = sales.groupby(["product_id", "sale_date"]).agg(
        revenue=("revenue", "sum"),
        quantity=("quantity", "sum"),
        invoices=("invoice_no", "nunique"),
    )
    matrices = [
        daily[name]
        .unstack(fill_value=0)
        .reindex(index=products, columns=dates, fill_value=0)
        .to_numpy()
        for name in daily
    ]
    return [
        np.pad(np.cumsum(matrix, axis=1), ((0, 0), (1, 0)))
        for matrix in [*matrices, matrices[0] > 0]
    ]


def run_models(sales, products, months):
    fields = [
        "sale_date",
        "invoice_no",
        "product_id",
        "customer_id",
        "country",
        "quantity",
        "revenue",
    ]
    records = pd.read_csv(
        sales,
        usecols=fields,
        dtype={"product_id": str, "invoice_no": str, "customer_id": str},
        parse_dates=["sale_date"],
    )
    records = records.loc[records.product_id.isin(products)]
    dates = pd.date_range(records.sale_date.min(), records.sale_date.max(), freq="D")
    domestic = records.country.eq("United Kingdom")
    identified = records.customer_id.notna()
    channels = (
        records.loc[domestic & identified],
        records.loc[domestic & ~identified],
        records.loc[~domestic],
    )
    print("Aggregate model", flush=True)
    base = generate(dates, products, channel_arrays(records, dates, products), months)
    from_channels = []
    for label, subset in zip(("UK with ID", "UK without ID", "other"), channels, strict=True):
        print(f"Channel: {label}", flush=True)
        forecast = generate(dates, products, channel_arrays(subset, dates, products), months)
        pd.testing.assert_frame_equal(base[KEYS], forecast[KEYS])
        from_channels.append(forecast[["actual", "history"]])
    total = sum(from_channels)
    np.testing.assert_allclose(base.actual, total.actual, atol=0.00001, rtol=0)
    return base.rename(columns={"history": "aggregate"}).assign(channels=total.history)


def evaluate(source, sales, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    products = rows["product"].unique()
    if (
        rows.empty
        or rows.duplicated(KEYS).any()
        or not rows.groupby("month").size().eq(len(products)).all()
    ):
        raise ValueError("Expected the same product cohort every month")
    predicted = run_models(sales, products, rows.month.unique())
    rows = rows.merge(predicted, on=KEYS, validate="one_to_one")
    np.testing.assert_allclose(rows.actual * 10_000, rows.actual_units, atol=0.01, rtol=0)
    anchor = rows.hurdle_units
    budget = anchor.groupby(rows.month).transform("sum")
    by_product = rows[["aggregate", "channels"]]
    totals = by_product.groupby(rows.month).transform("sum")
    if totals.le(0).any().any():
        raise ValueError("Expected positive monthly model totals")
    normalized = by_product.div(totals).mul(budget, axis=0)
    delta = normalized.channels - normalized["aggregate"]
    rank = anchor.groupby(rows.month).rank(method="first", ascending=False)
    selection = rows.month.le(SELECTION_END)
    early = rows.loc[selection]
    reference = (early.hurdle_units - early.actual_units).abs()
    chosen, best_gain, winner = None, 0, anchor
    for scope in ("all", "top481"):
        change = delta if scope == "all" else delta.where(rank.le(481), 0)
        for weight in (0.25, 0.5):
            raw = (anchor + weight * change).clip(lower=0)
            adjusted = raw * budget / raw.groupby(rows.month).transform("sum")
            gain = reference - (adjusted.loc[selection] - early.actual_units).abs()
            robust = gain.sum() > max(0, gain.groupby(early.month).sum().max())
            wape, _ = score(early.actual_units, adjusted.loc[selection])
            print(f"selection {scope}/{weight}: WAPE {wape:.4f}, robust {robust}")
            if robust and gain.sum() > best_gain:
                chosen, best_gain, winner = (scope, weight), gain.sum(), adjusted
    print(f"Selected on earlier months: {chosen}")
    for name, estimate in (("reference", anchor), ("selected", winner)):
        wape, bias = score(rows.loc[~selection, "actual_units"], estimate.loc[~selection])
        print(f"historical {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
    rows["channel_units"] = winner
    rows[[*KEYS, "actual_units", "hurdle_units", "channel_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
