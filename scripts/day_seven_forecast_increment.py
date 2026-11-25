"""Transfer the incremental forecast from two matched models at day seven."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

KEYS = ["month", "product"]
COLUMNS = ["adapter_True_g0.5", "adapter_False_g0.5"]


def apply_delta(panel, anchor, delta, gain):
    remaining = anchor - panel.observed.to_numpy()
    adjusted = pd.Series(np.maximum(0, remaining + gain * delta), index=panel.index)
    monthly_total = (
        pd.Series(remaining, index=panel.index).groupby(panel.month).transform("sum")
    )
    proposed_total = adjusted.groupby(panel.month).transform("sum")
    if (proposed_total <= 0).any():
        raise ValueError("Expected positive remaining monthly revenue")
    return (panel.observed + adjusted * (monthly_total / proposed_total)).to_numpy()


def evaluate(
    first,
    second,
    incumbent,
    output,
    ranked=False,
    gain=None,
    selection_column="d4_q0_alloc",
    eligible_by=None,
    matched_control=None,
    selection_start=None,
    compare_column=COLUMNS[1],
):
    rows = pd.read_csv(first, dtype={"product": str})
    if matched_control:
        original = pd.read_csv(
            matched_control, dtype={"product": str}, usecols=KEYS + [compare_column]
        ).rename(columns={compare_column: COLUMNS[1]})
        alternate = rows[compare_column].to_numpy()
        rows = rows.drop(columns=COLUMNS).copy()
        rows[COLUMNS[0]] = alternate
        rows = rows.merge(original, on=KEYS, validate="one_to_one")
    rows = rows.dropna(subset=COLUMNS)
    if second is not None:
        additional = pd.read_csv(second, dtype={"product": str}, usecols=KEYS + COLUMNS)
        rows = rows.merge(
            additional.dropna(subset=COLUMNS),
            on=KEYS,
            validate="one_to_one",
            suffixes=("", "_second"),
        )
    first_delta = rows[COLUMNS[0]].to_numpy() - rows[COLUMNS[1]].to_numpy()
    shapes = {"first": first_delta}
    if second is not None:
        second_delta = (
            rows[f"{COLUMNS[0]}_second"].to_numpy()
            - rows[f"{COLUMNS[1]}_second"].to_numpy()
        )
        average = (first_delta + second_delta) / 2
        shapes.update(
            second=second_delta,
            average=average,
            agreement=np.where(
                np.sign(first_delta) == np.sign(second_delta), average, 0
            ),
        )
    if ranked:
        ranks = (rows.d4_q0_alloc - rows.observed).groupby(rows.month).rank(pct=True)
        shapes = {
            f"{name}_top{100 - percentile}": np.where(
                ranks > percentile / 100, delta, 0
            )
            for name, delta in shapes.items()
            for percentile in (50, 80, 90)
        }
    if eligible_by:
        scoped = {}
        for columns in eligible_by:
            eligible = rows[columns.split(",")].gt(0).any(axis=1)
            scoped.update(
                {
                    f"{name}_on_{columns}": np.where(eligible, delta, 0)
                    for name, delta in shapes.items()
                }
            )
        shapes = scoped
    selection = rows.month.le("2011-05")
    if selection_start:
        selection &= rows.month.ge(selection_start)
    selection_anchor = rows.loc[selection, selection_column].to_numpy()
    actual = rows.loc[selection, "actual"].to_numpy()
    if not len(actual) or not np.isfinite(selection_anchor).all():
        raise ValueError("Expected a finite anchor on the earlier selection rows")
    scores = {}
    strengths = gain or (0.25, 0.5, 1.0)
    if any(not np.isfinite(value) or value < 0 for value in strengths):
        raise ValueError("Expected finite nonnegative adjustment strengths")
    for name, delta in shapes.items():
        for strength in strengths:
            forecast = apply_delta(
                rows[selection], selection_anchor, delta[selection], strength
            )
            scores[name, strength] = np.abs(forecast - actual).sum()
    name, gain = min(scores, key=scores.get)
    control_months = rows.month.gt("2011-05")
    control = rows.loc[control_months, KEYS + ["observed", "actual"]].assign(
        delta=shapes[name][control_months]
    )
    anchor = pd.read_csv(incumbent, dtype={"product": str}, usecols=KEYS + ["forecast"])
    control = control.merge(anchor, on=KEYS, validate="one_to_one", how="left")
    if control.forecast.isna().any():
        raise ValueError("Expected the incumbent forecast on every control row")
    control["forecast"] = apply_delta(
        control, control.forecast.to_numpy(), control.delta, gain
    )
    control.to_csv(
        output, columns=KEYS + ["observed", "actual", "forecast"], index=False, mode="x"
    )
    score = scores[name, gain] / actual.sum() * 100
    baseline = np.abs(selection_anchor - actual).sum() / actual.sum() * 100
    first_month = rows.loc[selection, "month"].min()
    print(
        f"Selected on closed months from {first_month} through May 2011: {name}, gain {gain}, WAPE {score:.6f} vs {baseline:.6f}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path, nargs="?")
    parser.add_argument("incumbent", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--ranked",
        action="store_true",
        help="Restrict adjustments to higher-revenue products",
    )
    parser.add_argument(
        "--gain",
        type=float,
        action="append",
        help="Offer this adjustment strength on selection months",
    )
    parser.add_argument(
        "--selection-column",
        default="d4_q0_alloc",
        help="Anchor forecast for earlier selection months",
    )
    parser.add_argument(
        "--eligible-by",
        action="append",
        help="Restrict a candidate to rows with a positive value in any comma-separated feature",
    )
    parser.add_argument(
        "--matched-control",
        type=Path,
        help="Compare each table's model without optional features",
    )
    parser.add_argument(
        "--selection-start", help="First earlier month used to select the adjustment"
    )
    parser.add_argument(
        "--compare-column",
        default=COLUMNS[1],
        help="Same forecast column to compare when a matched control is supplied",
    )
    evaluate(**vars(parser.parse_args()))
