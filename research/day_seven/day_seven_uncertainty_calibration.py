"""Calibrate uncertainty-scaled day-seven forecasts using closed months."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq


def scenarios(anchor, exposure, history):
    past_error, past_exposure = (
        np.stack(items) for items in zip(*history, strict=True)
    )
    errors = np.abs(past_error / past_exposure)
    pooled = np.median(errors)
    shrink = 5
    typical = (errors.sum(axis=0) + shrink * pooled) / (len(history) + shrink)
    return {
        "uniform": np.maximum(anchor, 1),
        "uncertainty": exposure * typical,
        "uncertainty_root": exposure * np.sqrt(typical),
    }


def adjust(anchor, direction, change):
    def remaining(step):
        return np.maximum(0, anchor + step * direction)

    desired = max(0, anchor.sum() + change)
    if desired == 0:
        return np.zeros_like(anchor)
    denominator = max(1e-9, direction.sum())
    if change >= 0:
        return remaining(change / denominator)
    lower = -1 - np.max(anchor / np.maximum(1e-9, direction))
    step = brentq(lambda value: remaining(value).sum() - desired, lower, 0)
    return remaining(step)


def evaluate(base_path, blend_path, output, conservative=False):
    rows = pd.read_csv(base_path, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    blend = pd.read_csv(blend_path, dtype={"product": str})
    keys = ["month", "product"]
    rows = rows.merge(
        blend[keys + ["fixed_False", "rolling_True"]],
        on=keys,
        how="left",
        validate="one_to_one",
    )
    history = []
    totals = []
    variants = {}
    for month, group in rows.groupby("month"):
        known = group.observed.to_numpy()
        realized = group.actual.to_numpy() - known
        raw = group.d4_q0_alloc.to_numpy() - known
        exposure = np.maximum(20, raw + known)
        if len(history) >= 3:
            closed = np.asarray(totals)
            selection_only = closed[:6]
            for source, calibration in (
                ("capped", selection_only),
                ("recent", closed[-6:]),
            ):
                market_adjustment = np.median(calibration[:, 0] / calibration[:, 1]) - 1
                for name in ("d4_q0_alloc", "fixed_False", "rolling_True"):
                    if group[name].isna().any():
                        continue
                    anchor = group[name].to_numpy() - known
                    for basis, direction in scenarios(
                        anchor, exposure, history
                    ).items():
                        estimated = raw.sum() * (1 + market_adjustment) + known.sum()
                        if conservative:
                            estimated *= 0.975
                        change = estimated - known.sum() - anchor.sum()
                        pred = adjust(anchor, direction, change)
                        label = f"{source}_{name}_{basis}"
                        variants.setdefault(label, np.full(len(rows), np.nan))[
                            group.index
                        ] = known + pred
        totals.append((realized.sum(), raw.sum()))
        history.append((realized - raw, exposure))
    check = rows.month.gt("2011-05")
    for name, forecast in variants.items():
        rows[name] = forecast
        error = (forecast - rows.actual)[check]
        total = rows.loc[check, "actual"].sum()
        print(
            name,
            "WAPE",
            100 * error.abs().sum() / total,
            "bias",
            100 * error.sum() / total,
        )
    rows.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base_path", "blend_path", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--conservative", action="store_true")
    evaluate(**vars(parser.parse_args()))
