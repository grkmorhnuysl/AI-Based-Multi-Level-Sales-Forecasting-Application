"""Evaluate early-month demand corrections without changing the issue date."""

import argparse
from pathlib import Path

import pandas as pd


def evaluate(source):
    rows = pd.read_csv(source, dtype={"product": str})
    frames = []
    for month, current in rows.groupby("month"):
        prior = rows[rows.month < month]
        current = current.copy()
        if prior.empty:
            current["correction"] = 1.0
        else:
            recent = prior[prior.month.isin(sorted(prior.month.unique())[-3:])]
            fixed = recent.groupby("product")[["actual", "forecast", "observed"]].sum()
            predicted = fixed.forecast - fixed.observed
            actual = fixed.actual - fixed.observed
            # Normalize out cohort trend before learning relative gains by product.
            cohort = actual.sum() / predicted.sum()
            correction = (actual + 1000 * cohort) / (predicted + 1000) / cohort
            current["correction"] = (
                current["product"].map(correction).fillna(1).clip(0.5, 2)
            )
        frames.append(current)
    rows = pd.concat(frames)
    remainder = rows.forecast - rows.observed
    select = rows.month <= "2011-05"
    for strength in (0.25, 0.5, 1):
        residual = remainder * rows.correction**strength
        for fraction in (0, 0.25, 0.5):
            implied = (rows.pace - rows.observed).clip(lower=0)
            cap = implied.clip(lower=residual * 0.5, upper=residual * 1.5)
            revised = residual * (1 - fraction) + cap * fraction
            pred = rows.observed + revised
            # Keep each issue's original cohort remainder estimate.
            mass = revised.groupby(rows.month).transform("sum")
            anchor = remainder.groupby(rows.month).transform("sum")
            normalized = rows.observed + revised * anchor / mass
            for name, values in (("raw", pred), ("cohort", normalized)):
                error = values - rows.actual
                print(
                    strength,
                    fraction,
                    name,
                    *[
                        (
                            round(
                                100 * error[mask].abs().sum() / rows.actual[mask].sum(),
                                3,
                            ),
                            round(100 * error[mask].sum() / rows.actual[mask].sum(), 3),
                        )
                        for mask in (select, ~select)
                    ],
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    evaluate(parser.parse_args().source)
