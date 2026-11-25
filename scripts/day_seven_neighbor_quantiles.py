"""Allocate a fixed monthly total using local distributions of historical errors."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from day_seven_distribution import mass_constrained_quantile
from day_seven_local_residual import predictors
from invoice_frequency_value_revenue import invoice_counts
from product_month_start_revenue import load_sales
from scipy.spatial import cKDTree

QUANTILES = np.linspace(0.05, 0.95, 19)
KEYS = ["month", "product"]


def local_quantiles(history, features, neighbors):
    old, errors, scale = map(np.concatenate, zip(*history, strict=True))
    spread = np.maximum(
        0.2, np.quantile(old, 0.9, axis=0) - np.quantile(old, 0.1, axis=0)
    )
    tree = cKDTree(old / spread)
    distance, indexes = tree.query(features / spread, k=neighbors, workers=2)
    weight = np.sqrt(scale[indexes]) / (0.18 + distance)
    values = errors[indexes]
    order = np.argsort(values, axis=1)
    values = np.take_along_axis(values, order, axis=1)
    cumulative = np.take_along_axis(weight, order, axis=1).cumsum(axis=1)
    cumulative /= cumulative[:, -1:]
    columns = [(cumulative < q).sum(axis=1) for q in QUANTILES]
    return np.take_along_axis(values, np.column_stack(columns), axis=1)


def evaluate(sales_path, reference, incumbent, output):
    panel = pd.read_csv(reference, dtype={"product": str}).sort_values(
        KEYS, ignore_index=True
    )
    prior = pd.read_csv(incumbent, dtype={"product": str}, usecols=KEYS + ["forecast"])
    panel = panel.merge(
        prior.rename(columns={"forecast": "incumbent"}),
        on=KEYS,
        validate="one_to_one",
        how="left",
    )
    panel["anchor"] = panel.incumbent.fillna(panel.d4_q0_alloc)
    products = panel["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(panel.month.max()).end_time.normalize()
    )
    cash = load_sales(sales_path, products, dates)["revenue"]
    invoices = invoice_counts(sales_path, products, dates)
    history, candidates = [], {}
    for month, rows in panel.groupby("month"):
        known = rows.observed.to_numpy()
        base = rows.d4_q0_alloc.to_numpy() - known
        anchor = rows.anchor.to_numpy() - known
        x, scale, seen = predictors(cash, invoices, dates, month, base)
        np.testing.assert_allclose(seen, known, atol=1e-4)
        if len(history) >= 3:
            for neighbors in (60, 180):
                residual = local_quantiles(history, x, neighbors)
                for gain in (0.35, 0.7, 1.0):
                    q = np.maximum(
                        0, anchor[:, None] + (gain * scale[:, None]) * residual
                    )
                    result = mass_constrained_quantile(q, anchor.sum())
                    candidates.setdefault(
                        (neighbors, gain), np.full(len(panel), np.nan)
                    )[rows.index] = known + result
        error = (rows.actual.to_numpy() - known - base) / scale
        history.append((x, np.clip(error, -3, 3), scale))

    selection = panel.month.between("2011-03", "2011-05")
    actual = panel.loc[selection, "actual"].to_numpy()
    errors = {
        name: np.abs(values[selection] - actual).sum()
        for name, values in candidates.items()
    }
    config = min(errors, key=errors.get)
    control = panel.month.gt("2011-05")
    selected = panel.loc[control, KEYS + ["observed", "actual"]].assign(
        forecast=candidates[config][control]
    )
    selected.to_csv(output, index=False, mode="x")
    print("Selected March-May", config, "WAPE", 100 * errors[config] / actual.sum())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "reference", "incumbent", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
