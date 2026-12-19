"""Test whether model disagreement locates actionable month-start forecast errors."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from month_start_calibration import KEYS, score
from month_start_product_mix import SELECTION_END

ANCHOR = "hurdle_units"
EXPERTS = [
    ("month-start-pooled-mix.csv", "absolute"),
    ("month-start-pooled-mix.csv", "squared"),
    ("month-start-pooled-mix.csv", "log"),
    ("month-start-chronos-mix.csv", "chronos_units"),
    ("month-start-quantity-tail.csv", "orders_units"),
    ("month-start-weekly-quantity.csv", "weekly_units"),
    ("month-start-identity-quantity.csv", "identity_units"),
]


def load(directory):
    keys = [*KEYS, "actual_units"]
    rows = pd.read_csv(
        directory / "month-start-chronos-hurdle-verified.csv",
        usecols=[*keys, ANCHOR],
        dtype={"product": str},
    ).sort_values(KEYS, ignore_index=True)
    if rows.empty or rows.duplicated(KEYS).any():
        raise ValueError("Expected distinct product-month rows")
    columns = [ANCHOR]
    for index, (name, field) in enumerate(EXPERTS):
        source = pd.read_csv(
            directory / name, usecols=[*keys, field], dtype={"product": str}
        ).sort_values(KEYS, ignore_index=True)
        pd.testing.assert_frame_equal(rows[keys], source[keys])
        column = f"expert_{index}"
        rows[column] = source[field]
        columns.append(column)
    if not np.isfinite(rows[columns]).all().all() or rows[columns].lt(0).any().any():
        raise ValueError("Expected finite non-negative expert forecasts")
    totals = rows.groupby("month")[columns].transform("sum")
    if totals.le(0).any().any():
        raise ValueError("Expected positive expert monthly totals")
    matrix = rows[columns].divide(totals).multiply(totals[ANCHOR], axis=0).to_numpy()
    return rows, matrix


def estimate(history, groups):
    past = pd.concat(history[-6:], ignore_index=True)
    calibration = past.groupby("group").agg(
        risk=("absolute", "mean"),
        direction=("signed", "median"),
        count=("signed", "size"),
    )
    confidence = calibration["count"] / (calibration["count"] + 50)
    risk = 1 + (calibration.risk - 1) * confidence
    signed = calibration.direction * confidence
    return risk.reindex(groups, fill_value=1).to_numpy(), signed.reindex(
        groups, fill_value=0
    ).to_numpy()


def generate(rows, matrix):
    reference = rows[ANCHOR]
    candidates = {"reference": reference.copy()}
    diagnostics = []
    history = []
    for month, group in rows.groupby("month", sort=True):
        anchor = group[ANCHOR].to_numpy()
        scale = np.maximum(100 * 10_000, anchor)
        experts = matrix[group.index]
        rank = group[ANCHOR].rank(method="first", ascending=False)
        band = np.searchsorted([100, 481, 1200], rank)
        spread = pd.Series(np.ptp(experts, axis=1) / scale, index=group.index)
        disagreement = spread.groupby(band).rank(method="first", pct=True)
        cells = band * 3 + np.searchsorted([1 / 3, 2 / 3], disagreement)
        realized = group.actual_units.to_numpy()
        if len(history) >= 2:
            relative, signed = estimate(history, cells)
            expected_loss = scale * relative
            risk_rank = pd.Series(expected_loss, index=group.index).rank(
                method="first", ascending=False
            )
            loss = np.abs(realized - anchor)
            for count in (100, 481):
                active = risk_rank.le(count).to_numpy()
                diagnostics.append(
                    (
                        month,
                        count,
                        loss[active].sum(),
                        loss[rank.le(count)].sum(),
                        loss.sum(),
                    )
                )
                signals = {
                    "median": np.median(experts, axis=1) - anchor,
                    "bias": signed * scale,
                }
                for name, signal in signals.items():
                    for gain in (0.25, 0.5):
                        adjusted = np.maximum(
                            0, anchor + gain * np.where(active, signal, 0)
                        )
                        adjusted *= anchor.sum() / adjusted.sum()
                        key = (name, count, gain)
                        if key not in candidates:
                            candidates[key] = reference.copy()
                        candidates[key].loc[group.index] = adjusted
        neutral = realized * (anchor.sum() / realized.sum())
        history.append(
            pd.DataFrame(
                {
                    "group": cells,
                    "absolute": (np.abs(realized - anchor) / scale).clip(0, 4),
                    "signed": ((neutral - anchor) / scale).clip(-1, 1),
                }
            )
        )
    return candidates, pd.DataFrame(
        diagnostics, columns=["month", "count", "risk_loss", "top_loss", "all_loss"]
    )


def evaluate(directory, output):
    rows, matrix = load(directory)
    selection = rows.loc[rows.month.le(SELECTION_END)]
    early, _ = generate(selection, matrix)
    candidates, diagnostic = generate(rows, matrix)
    selection = selection.loc[selection.month.isin(diagnostic.month)]
    eligible = ["reference"]
    gains = {}
    for name, forecast in candidates.items():
        pd.testing.assert_series_equal(forecast.loc[early[name].index], early[name])
        np.testing.assert_allclose(
            forecast.groupby(rows.month).sum(), rows[ANCHOR].groupby(rows.month).sum()
        )
        error = (selection.actual_units - forecast.loc[selection.index]).abs()
        saved = (selection.actual_units - selection[ANCHOR]).abs() - error
        gains[name] = saved.sum()
        stable = gains[name] > max(0, saved.groupby(selection.month).sum().max())
        if stable:
            eligible.append(name)
        print(
            f"selection {name}: WAPE {100 * error.sum() / selection.actual_units.sum():.4f}, stable={stable}"
        )
    winner = max(eligible, key=gains.get)
    for month, group in rows.groupby("month", sort=True):
        prefix = rows.loc[rows.month.le(month)].copy()
        prefix.loc[group.index, "actual_units"] = group.actual_units.iloc[
            ::-1
        ].to_numpy()
        altered, _ = generate(prefix, matrix)
        for key, values in altered.items():
            pd.testing.assert_series_equal(
                values.loc[group.index], candidates[key].loc[group.index]
            )
    historical = rows.loc[rows.month.gt(SELECTION_END)]
    for name in dict.fromkeys(("reference", winner)):
        wape, bias = score(
            historical.actual_units, candidates[name].loc[historical.index]
        )
        print(f"historical {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
    for phase, data in diagnostic.groupby(
        np.where(diagnostic.month.le(SELECTION_END), "selection", "historical")
    ):
        for count, block in data.groupby("count"):
            risk, ranking = (
                100 * block[["risk_loss", "top_loss"]].sum() / block.all_loss.sum()
            )
            print(
                f"{phase} top {count}: risk {risk:.2f}% of error, revenue rank {ranking:.2f}%"
            )
    rows["candidate_units"] = candidates[winner]
    rows[[*KEYS, "actual_units", ANCHOR, "candidate_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    evaluate(**vars(parser.parse_args()))
