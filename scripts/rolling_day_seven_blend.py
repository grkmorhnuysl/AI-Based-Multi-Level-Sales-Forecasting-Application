"""Weight complementary remaining-revenue models with closed months only."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from day_seven_model_combination import fit

CANDIDATES = {
    "remaining-revenue-residual.csv": [
        "d2_q0.5_s1_ref",
        "d3_q0_s1_ref",
        "d3_q0_s0.5_raw",
    ],
    "invoice-graph-day-seven.csv": ["squarederror_blend", "tweedie_blend"],
    "large-invoice-day-seven.csv": ["allocated_0.5", "blend_0.5"],
}


def evaluate(directory, output, expanded=False, peer_segment=False):
    rows = pd.read_csv(directory / "product-month-start.csv", dtype={"product": str})
    columns = ["forecast", "d4_q0_alloc"]
    candidates = CANDIDATES.copy()
    if expanded:
        candidates["invoice-frequency-value.csv"] = [
            "squarederror_1_blend",
            "tweedie_1_blend",
        ]
        candidates["channel-day-seven.csv"] = ["blend_1", "blend_1.5"]
    if peer_segment:
        candidates["catalog-peer-day-seven.csv"] = ["depth6_blend"]
        candidates["new-buyer-day-seven.csv"] = ["d4_blend"]
    for path, names in candidates.items():
        next_frame = pd.read_csv(
            directory / path,
            dtype={"product": str},
            usecols=["month", "product", *names],
        )
        labels = {name: f"{Path(path).stem}_{name}" for name in names}
        rows = rows.merge(
            next_frame.rename(columns=labels),
            on=["month", "product"],
            validate="one_to_one",
        )
        columns.extend(labels.values())
    rows = rows.loc[rows.month.ge("2011-03")].reset_index(drop=True)
    known = rows.observed.to_numpy()
    matrix = np.maximum(0, rows[columns].to_numpy() - known[:, None])
    if peer_segment:
        active = known > 0
        matrix = np.column_stack(
            [matrix * active[:, None], matrix * (~active)[:, None]]
        )
    remainder = rows.actual.to_numpy() - known
    months = sorted(rows.month.unique())
    for month in months[3:]:
        training = rows.month.between("2011-03", "2011-05")
        available = rows.month.lt(month)
        current = rows.month.eq(month)
        for name, allowed in [("fixed", training), ("rolling", available)]:
            for constrained in (False, True):
                target = remainder[allowed].sum() if constrained else None
                weights = fit(matrix[allowed], remainder[allowed], target)
                rows.loc[current, f"{name}_{constrained}"] = (
                    known[current] + matrix[current] @ weights
                )
        print(month, flush=True)
    control = rows.month.ge("2011-06")
    denominator = rows.loc[control, "actual"].sum()
    for name in ("fixed_False", "fixed_True", "rolling_False", "rolling_True"):
        error = rows.loc[control, name] - rows.loc[control, "actual"]
        print(
            name,
            "WAPE",
            100 * error.abs().sum() / denominator,
            "bias",
            100 * error.sum() / denominator,
        )
    rows.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--expanded", action="store_true")
    parser.add_argument("--peer-segment", action="store_true")
    evaluate(**vars(parser.parse_args()))
