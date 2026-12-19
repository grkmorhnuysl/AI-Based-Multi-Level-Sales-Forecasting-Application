"""Measure the hindsight value of next-month volumes, not a deployable forecast."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from month_start_calibration import KEYS, score
from month_start_pooled_mix import load_series
from month_start_product_mix import SELECTION_END

SCALE = 10_000


def historical_rate(revenue, denominator, issue):
    start = issue - 84
    amount = revenue[:, issue] - revenue[:, start]
    count = denominator[:, issue] - denominator[:, start]
    older = revenue[:, issue] / np.maximum(1, denominator[:, issue])
    return np.divide(amount, count, out=older, where=count > 0)


def evaluate(source, sales, output, source_column="chronos_units", priority_list=None):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    products = rows["product"].unique()
    if (
        rows.empty
        or rows.duplicated(KEYS).any()
        or not rows.groupby("month").size().eq(len(products)).all()
    ):
        raise ValueError("Expected the same product cohort every month")
    dates, (money, units, invoices, _) = load_series(sales, products, enriched=False)
    reference = rows[source_column]
    rank = reference.groupby(rows.month).rank(method="first", ascending=False)
    first = dates.get_loc(pd.Timestamp(rows.month.min()))
    if first < 84:
        raise ValueError("Expected at least 84 days before the first issue")
    rank_before_first_issue = (
        pd.Series(money[:, first] - money[:, first - 84], index=products)
        .rank(method="first", ascending=False)
        .astype(int)
    )
    fixed_rank = rows["product"].map(rank_before_first_issue)
    candidates = {"reference": reference}
    for label, future_count in (("quantity", units), ("invoice_count", invoices)):
        informed = reference.copy()
        for month, group in rows.groupby("month", sort=True):
            issue = pd.Timestamp(month)
            start = dates.get_loc(issue)
            end = start + issue.days_in_month
            expected_actual = (money[:, end] - money[:, start]) * SCALE
            np.testing.assert_allclose(expected_actual, group.actual_units, atol=0.01, rtol=0)
            known_rate = historical_rate(money, future_count, start)
            hindsight = future_count[:, end] - future_count[:, start]
            informed.loc[group.index] = known_rate * hindsight * SCALE
        for count in (100, 481, len(products)):
            candidates[f"{label}_{count}"] = informed.where(rank.le(count), reference)
        if label == "quantity":
            for count in (100, 250, 481):
                candidates[f"quantity_fixed_{count}"] = informed.where(
                    fixed_rank.le(count), reference
                )
    ideal = candidates["quantity_481"]
    for fraction in (0.25, 0.5, 0.75):
        candidates[f"quantity_481_effect_{fraction}"] = reference + fraction * (ideal - reference)
    results = []
    for partition, mask in (
        ("selection", rows.month.le(SELECTION_END)),
        ("historical", rows.month.gt(SELECTION_END)),
    ):
        reference_loss = (reference[mask] - rows.actual_units[mask]).abs().sum()
        for name, forecast in candidates.items():
            wape, bias = score(rows.actual_units[mask], forecast[mask])
            loss = (forecast[mask] - rows.actual_units[mask]).abs().sum()
            print(f"{partition} {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
            results.append(
                dict(
                    partition=partition,
                    diagnostic=name,
                    wape=wape,
                    bias=bias,
                    absolute_gbp_saved=(reference_loss - loss) / SCALE,
                )
            )
    pd.DataFrame(results).to_csv(output, index=False, mode="x")
    if priority_list:
        codes = rank_before_first_issue.loc[rank_before_first_issue.le(481)].sort_values()
        codes.rename_axis("product_id").rename("priority").to_csv(priority_list, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    parser.add_argument("--source-column", default="chronos_units")
    parser.add_argument("--priority-list", type=Path)
    evaluate(**vars(parser.parse_args()))
