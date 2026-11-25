"""Select demand-share corrections by volume and first-week activity."""

import argparse
import itertools
from pathlib import Path

import numpy as np
import pandas as pd


def combine(factor, selected, segment, month, remaining):
    correction = factor[np.arange(len(remaining)), np.asarray(selected)[segment]]
    allocated = remaining * correction
    numerator = np.bincount(month, weights=remaining)
    denominator = np.bincount(month, weights=allocated)
    return allocated * (numerator / denominator)[month]


def evaluate(source, analog, anchor, output):
    keys = ["month", "product"]
    rows = pd.read_csv(source, dtype={"product": str})
    other = pd.read_csv(analog, dtype={"product": str})
    base = pd.read_csv(anchor, dtype={"product": str})
    column = "capped_fixed_False_uncertainty_root"
    shape_columns = [name for name in rows if name.startswith("ridge")]
    analog = {name: "analog_" + name for name in shape_columns}
    rows = rows.merge(
        other[keys + shape_columns].rename(columns=analog),
        on=keys,
        validate="one_to_one",
    )
    rows = rows.merge(base[keys + [column]], on=keys, validate="one_to_one")
    shape_columns += list(analog.values())
    early = rows.observed.to_numpy()
    known = rows.d4_q0_alloc.to_numpy() - early
    factors = np.column_stack(
        [
            np.ones(len(rows)),
            np.divide(
                rows[shape_columns].to_numpy() - early[:, None],
                known[:, None],
                out=np.ones((len(rows), len(shape_columns))),
                where=known[:, None] > 1e-8,
            ),
        ]
    )
    selection = rows.month.le("2011-05").to_numpy()
    high = rows.d4_q0_alloc >= rows.groupby("month").d4_q0_alloc.transform(
        "quantile", q=0.8
    )
    segment = np.where(early <= 0, 0, np.where(high, 2, 1))
    selection_month = pd.factorize(rows.loc[selection, "month"])[0]
    selection_factors = factors[selection]
    selection_segments = segment[selection]
    forecasts = rows.forecast.to_numpy()[selection] - early[selection]
    actual = rows.actual.to_numpy() - early
    selection_actual = actual[selection]
    best = min(
        itertools.product(range(factors.shape[1]), repeat=3),
        key=lambda settings: np.abs(
            combine(
                selection_factors,
                settings,
                selection_segments,
                selection_month,
                forecasts,
            )
            - selection_actual
        ).sum(),
    )
    control = ~selection
    remaining = rows.loc[control, column].to_numpy() - early[control]
    control_month = pd.factorize(rows.loc[control, "month"])[0]
    revised = combine(
        factors[control], best, segment[control], control_month, remaining
    )
    panel = rows.loc[control].copy()
    panel["forecast"] = early[control] + revised
    panel.to_csv(output, index=False, mode="x")
    names = ["unchanged", *shape_columns]
    print("Choices", [names[index] for index in best])
    for series in (column, "forecast"):
        error = panel[series] - panel.actual
        print(
            series,
            "WAPE",
            100 * error.abs().sum() / panel.actual.sum(),
            "bias",
            100 * error.sum() / panel.actual.sum(),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "analog", "anchor", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
