"""Measure how much fixed product allocations could gain from monthly total calibration."""

import argparse
from pathlib import Path

import numpy as np
from day_seven_model_combination import fit
from verify_day_seven_target import read_panel


def evaluate(source, column):
    rows = read_panel(source, column)
    actual = rows.actual.to_numpy()
    observed = rows.observed.to_numpy()
    baseline = rows[column].to_numpy()
    remaining = baseline - observed
    target = actual - observed
    calendar = sorted(rows.month.unique())
    design = np.column_stack(
        [(rows.month == month).to_numpy() * remaining for month in calendar]
    )
    tolerance = 0.05 * actual.sum() / target.sum()
    forecasts = {
        "candidate": baseline,
        # The settings below explicitly use the realized control month totals.
        "actual_month_totals": observed
        + design
        @ np.array(
            [
                target[rows.month.eq(month)].sum()
                / remaining[rows.month.eq(month)].sum()
                for month in calendar
            ]
        ),
    }
    for name, constrained in (("optimal", False), ("optimal_with_bias", True)):
        coeff = fit(
            design,
            target,
            target.sum() if constrained else None,
            tolerance,
            max_weight=None,
        )
        forecasts[name] = observed + design @ coeff
        print(name, dict(zip(calendar, coeff, strict=True)))
    for name, pred in forecasts.items():
        error = pred - actual
        print(
            name,
            "WAPE",
            100 * abs(error).sum() / actual.sum(),
            "bias",
            100 * error.sum() / actual.sum(),
        )
    for month in calendar:
        mask = rows.month.eq(month)
        error = baseline[mask] - actual[mask]
        print(
            month,
            "WAPE",
            100 * abs(error).sum() / actual[mask].sum(),
            "bias",
            100 * error.sum() / actual[mask].sum(),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("column")
    evaluate(**vars(parser.parse_args()))
