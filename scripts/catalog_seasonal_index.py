"""Monthly product forecast adjusted by last year's catalog-word seasonality."""

import argparse
import re
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd


def evaluate(errors, sales, output):
    rows = pd.read_csv(errors, dtype={"product": str})
    frame = pd.read_csv(
        sales,
        usecols=["sale_date", "product_id", "description", "revenue"],
        dtype={"product_id": str},
    )
    frame = frame[frame.product_id.isin(rows["product"])]
    products = sorted(rows["product"].unique())
    monthly = (
        frame.assign(month=frame.sale_date.str[:7])
        .groupby(["product_id", "month"])
        .revenue.sum()
        .unstack(fill_value=0)
        .reindex(products)
    )
    groups = defaultdict(list)
    descriptions = (
        frame[frame.sale_date < "2010-12-01"].groupby("product_id").description.first()
    )
    for index, product in enumerate(products):
        for word in set(
            re.findall(r"[A-Z]{3,}", str(descriptions.get(product, "")).upper())
        ):
            groups[word].append(index)
    for month in sorted(rows.month.unique()):
        previous = str(pd.Period(month, freq="M") - 12)
        # Compare last year's target to its neighbouring months, including the
        # following months (all closed before this year's forecast date).
        year = pd.Period(previous, freq="M")
        neighbors = [str(year + i) for i in (-2, -1, 1, 2) if str(year + i) in monthly]
        target = monthly[previous].to_numpy()
        typical = monthly[neighbors].mean(axis=1).to_numpy()
        norm = target.sum() / typical.sum()
        votes = defaultdict(list)
        for indices in groups.values():
            if len(indices) < 5:
                continue
            base = typical[indices].sum()
            amount = target[indices].sum()
            # Leave the product itself out of its peer seasonal estimate.
            for i in indices:
                ratio = (
                    (amount - target[i] + 500 * norm) / (base - typical[i] + 500) / norm
                )
                votes[i].append(np.log(np.clip(ratio, 0.25, 4)))
        factors = np.exp(
            [np.median(votes[i]) if votes[i] else 0 for i in range(len(products))]
        )
        current = rows.month == month
        reference = rows.loc[current, "forecast_units"]
        adjusted = (
            reference
            * rows.loc[current, "product"].map(dict(zip(products, factors))) ** 0.5
        )
        rows.loc[current, "peer_forecast_units"] = (
            adjusted * reference.sum() / adjusted.sum()
        )
    rows.to_csv(output, index=False, mode="x")
    for name in ["forecast_units", "peer_forecast_units"]:
        error = rows[name] - rows.actual_units
        print(
            name,
            100 * error.abs().sum() / rows.actual_units.sum(),
            100 * error.sum() / rows.actual_units.sum(),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("errors", "sales", "output"):
        parser.add_argument(argument, type=Path)
    evaluate(**vars(parser.parse_args()))
