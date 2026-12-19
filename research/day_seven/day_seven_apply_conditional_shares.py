"""Transfer a selection-chosen product-share adjustment onto the calibrated forecast."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def evaluate(
    shape_path,
    calibrated_path,
    output,
    column_prefix="ridge",
    anchor_column="capped_fixed_False_uncertainty_root",
):
    keys = ["month", "product"]
    initial = pd.read_csv(shape_path, dtype={"product": str})
    calibrated = pd.read_csv(calibrated_path, dtype={"product": str})
    selection = initial.month.le("2011-05")
    shapes = [name for name in initial if name.startswith(column_prefix)]
    supported = initial.loc[selection, shapes].notna()
    if (
        not shapes
        or not supported.all(axis=1).any()
        or supported.nunique(axis=1).gt(1).any()
    ):
        raise ValueError(
            "Expected all shape candidates to score the same selection rows"
        )
    selected = min(
        shapes,
        key=lambda name: (
            (initial.loc[selection, name] - initial.loc[selection, "actual"])
            .abs()
            .sum()
        ),
    )
    anchor_name = (
        "anchor_forecast" if anchor_column in initial.columns else anchor_column
    )
    control = initial.loc[~selection].merge(
        calibrated[keys + [anchor_column]].rename(columns={anchor_column: anchor_name}),
        on=keys,
        how="left",
        validate="one_to_one",
    )
    if control[[anchor_name, selected]].isna().any().any():
        raise ValueError(
            "Expected an anchor and a selected forecast for every control row"
        )
    control["forecast"] = control[anchor_name]
    for _, subset in control.groupby("month"):
        seen = subset.observed
        old = subset.d4_q0_alloc - seen
        ratio = np.divide(
            (subset[selected] - seen).to_numpy(),
            old.to_numpy(),
            out=np.ones(len(subset)),
            where=old.to_numpy() > 1e-8,
        )
        remainder = subset[anchor_name] - seen
        changed = remainder * ratio
        control.loc[subset.index, "forecast"] = (
            seen + changed * remainder.sum() / changed.sum()
        )
    control.to_csv(output, index=False, mode="x")
    print("Selected on available months through May 2011:", selected)
    for name in (anchor_name, "forecast"):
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
    for field in ("shape_path", "calibrated_path", "output"):
        parser.add_argument(field, type=Path)
    parser.add_argument("--column-prefix", default="ridge")
    parser.add_argument(
        "--anchor-column", default="capped_fixed_False_uncertainty_root"
    )
    evaluate(**vars(parser.parse_args()))
