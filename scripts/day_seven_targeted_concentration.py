"""Apply customer concentration estimates only where first-week sales are concentrated."""

import argparse
import itertools
from pathlib import Path

import numpy as np
import pandas as pd
from day_seven_buyer_concentration import concentration
from day_seven_reorder_timing import customer_visits


def revised(frame, base, name, threshold, intensity):
    known = frame.observed.to_numpy()
    ordinary = frame.d4_q0_alloc.to_numpy() - known
    shape = frame[name].to_numpy() - known
    ratio = np.divide(shape, ordinary, out=np.ones(len(frame)), where=ordinary > 1e-8)
    apply = (
        frame.observed.gt(0).to_numpy() & frame.largest_buyer.ge(threshold).to_numpy()
    )
    remaining = frame[base].to_numpy() - known
    updated = remaining * (1 + intensity * np.where(apply, ratio - 1, 0))
    labels = pd.factorize(frame.month)[0]
    total = np.bincount(labels, weights=remaining)
    new = np.bincount(labels, weights=updated)
    return known + updated * (total / new)[labels]


def evaluate(sales_path, source, anchor, output):
    rows = pd.read_csv(source, dtype={"product": str})
    visits = customer_visits(sales_path, rows["product"].unique())
    for month, group in rows.groupby("month"):
        values = concentration(
            visits, group["product"].to_numpy(), pd.Timestamp(month + "-08")
        )
        rows.loc[group.index, "largest_buyer"] = values[:, 0]
    selection = rows[rows.month.le("2011-05")]
    options = itertools.product(
        ("concentration_True_blend", "concentration_True_allocated"),
        (0.5, 0.75, 0.9),
        (0, 0.5, 1),
    )
    decision = min(
        options,
        key=lambda settings: abs(
            revised(selection, "d4_q0_alloc", *settings) - selection.actual
        ).sum(),
    )
    keys = ["month", "product"]
    base = pd.read_csv(
        anchor, dtype={"product": str}, usecols=[*keys, "forecast"]
    ).rename(columns={"forecast": "anchor"})
    panel = rows[rows.month.gt("2011-05")].merge(base, on=keys, validate="one_to_one")
    panel["forecast"] = revised(panel, "anchor", *decision)
    panel.to_csv(output, index=False, mode="x")
    print("Selected", decision)
    for name in ("anchor", "forecast"):
        error = panel[name] - panel.actual
        print(
            name,
            "WAPE",
            100 * error.abs().sum() / panel.actual.sum(),
            "bias",
            100 * error.sum() / panel.actual.sum(),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "source", "anchor", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
