"""Learn persistent product allocation errors under a fixed monthly total."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from day_seven_forecast_increment import COLUMNS, KEYS, apply_delta


def anchor_panel(directory):
    dtype = {"product": str}
    panel = pd.read_csv(directory / "product-month-start.csv", dtype=dtype)
    differences = []
    for name in ("invoice-sessions", "local-weekly"):
        rows = pd.read_csv(directory / f"day-seven-{name}-adapter.csv", dtype=dtype)
        rows[name] = rows[COLUMNS[0]] - rows[COLUMNS[1]]
        differences.append(rows[KEYS + [name]])
    first, second = differences
    panel = panel.merge(first, on=KEYS, validate="one_to_one").merge(
        second, on=KEYS, validate="one_to_one"
    )
    session, weekly = (
        panel["invoice-sessions"].fillna(0),
        panel["local-weekly"].fillna(0),
    )
    delta = ((session + weekly) / 2).where(np.sign(session) == np.sign(weekly), 0)
    panel["selection_anchor"] = apply_delta(panel, panel.d4_q0_alloc, delta, 1)
    control = pd.read_csv(
        directory / "day-seven-session-weekly-increment.csv",
        dtype=dtype,
        usecols=KEYS + ["forecast"],
    )
    panel = panel.merge(
        control.rename(columns={"forecast": "control_anchor"}),
        on=KEYS,
        validate="one_to_one",
        how="left",
    ).sort_values(KEYS, ignore_index=True)
    if panel.loc[panel.month.gt("2011-05"), "control_anchor"].isna().any():
        raise ValueError("Expected the established forecast on every control row")
    panel["anchor"] = panel.control_anchor.fillna(panel.selection_anchor)
    return panel


def centered_errors(anchor, target):
    actual_share = target * (anchor.sum() / target.sum())
    floor = np.maximum(25, anchor)
    error = (actual_share - anchor) / floor
    return np.clip(error, -1, 2), floor


def estimated_bias(errors, exposure, half_life):
    age = np.arange(len(errors) - 1, -1, -1, dtype=float)
    weights = (0.5 ** (age / half_life))[:, None] * np.minimum(1500, exposure)
    pooled = (errors * weights).sum() / weights.sum()
    mean = ((errors - pooled) * weights).sum(axis=0) / (weights.sum(axis=0) + 700)
    # Shrink the mean more where the error changes direction from month to month.
    direction = ((errors > 0) * weights).sum(axis=0) / weights.sum(axis=0)
    return mean, mean * (2 * np.abs(direction - 0.5))


def evaluate(directory, output):
    panel = anchor_panel(directory)
    history, predictions = [], {}
    for month, rows in panel.groupby("month"):
        anchor = rows.anchor.to_numpy()
        observed = rows.observed.to_numpy()
        remainder = anchor - observed
        size = np.maximum(25, remainder)
        rank = pd.Series(remainder).rank(pct=True).to_numpy()
        if len(history) >= 3:
            error, exposure = map(np.stack, zip(*history, strict=True))
            for half_life in (2, 6):
                effects = estimated_bias(error, exposure, half_life)
                for stable, effect in enumerate(effects):
                    for percentile in (0, 0.5, 0.8):
                        delta = np.where(rank > percentile, size * effect, 0)
                        for gain in (0.35, 0.7, 1.0):
                            key = (half_life, stable, percentile, gain)
                            predictions.setdefault(key, np.full(len(panel), np.nan))[
                                rows.index
                            ] = apply_delta(rows, anchor, delta, gain)
        history.append(centered_errors(remainder, rows.actual.to_numpy() - observed))

    selection = panel.month.between("2011-03", "2011-05")
    actual = panel.loc[selection, "actual"].to_numpy()
    scores = {
        name: np.abs(forecast[selection] - actual).sum()
        for name, forecast in predictions.items()
    }
    chosen = min(scores, key=scores.get)
    baseline = np.abs(panel.loc[selection, "anchor"] - actual).sum()
    control = panel.month.gt("2011-05")
    panel.loc[control, KEYS + ["observed", "actual"]].assign(
        forecast=predictions[chosen][control]
    ).to_csv(output, index=False, mode="x")
    print(
        "March-May chosen",
        chosen,
        "WAPE",
        100 * scores[chosen] / actual.sum(),
        "versus",
        100 * baseline / actual.sum(),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("directory", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
