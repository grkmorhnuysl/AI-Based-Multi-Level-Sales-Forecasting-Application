"""Correct SKU-specific misallocation when earlier closes agree on its direction."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from verify_day_seven_target import KEYS, read_panel


def correction(history):
    previous = history[-4:]
    relatives = np.stack(previous)
    center = np.median(relatives, axis=0)
    agreement = np.mean(np.sign(relatives) == np.sign(center), axis=0)
    return {
        "median": center,
        "consistent": np.where(agreement >= 0.75, center, 0),
    }


def transition_effect(history, ranks, current_rank):
    previous = np.stack(history[:-1])
    following = np.stack(history[1:])
    past_ranks = np.stack(ranks[1:])
    regimes = (past_ranks > 100).astype(int) + (past_ranks > 481)
    current = (current_rank > 100).astype(int) + (current_rank > 481)
    coefficients = []
    for group in (0, 1, 2):
        mask = regimes == group
        x, y = previous[mask], following[mask]
        coefficients.append(np.clip((x @ y) / (x @ x + 50), -0.5, 0.5))
    return history[-1] * np.asarray(coefficients)[current]


def run(source, archive, output, transitions=False):
    control = read_panel(source, "forecast").rename(columns={"forecast": "anchor"})
    first = control.month.min()
    selection = pd.read_csv(archive, dtype={"product": str},
                            usecols=KEYS + ["observed", "actual", "adapter_False_g0.5"])
    selection = selection.loc[selection.month.between("2010-12", "2011-05")].rename(
        columns={"adapter_False_g0.5": "anchor"}
    )
    if selection.duplicated(KEYS).any() or not np.isfinite(selection.anchor).all():
        raise ValueError("Expected valid distinct earlier product forecasts")
    panel = pd.concat([selection, control], ignore_index=True).sort_values(KEYS)
    products = control["product"].unique()
    kinds = ("transition",) if transitions else ("median", "consistent")
    options = [("base", 0, 0)] + [
        (kind, count, gain) for kind in kinds
        for count in (100, 481, 2403) for gain in (0.25, 0.5, 1)
    ]
    losses = dict.fromkeys(options, 0.0)
    history = []
    ranks = []
    locked = None
    for month, group in panel.groupby("month", sort=True):
        np.testing.assert_array_equal(group["product"], products)
        if month == first:
            locked = min(options, key=losses.get)
            print("Chosen on earlier months:", locked)
            losses = dict.fromkeys(options, 0.0)
        seen = group.observed.to_numpy()
        base = np.maximum(0, group.anchor.to_numpy() - seen)
        actual = group.actual.to_numpy() - seen
        scale = np.maximum(50, base)
        order = pd.Series(base).rank(method="first", ascending=False).to_numpy()
        if len(history) >= 3:
            effects = {"transition": transition_effect(history, ranks, order)} if transitions else correction(history)
            for option in options:
                kind, count, gain = option
                revised = np.maximum(0, base + np.where(order <= count, effects[kind] * scale * gain, 0)) if gain else base
                forecast = revised * base.sum() / revised.sum()
                losses[option] += np.abs(forecast - actual).sum()
                if option == locked:
                    panel.loc[group.index, "forecast"] = seen + forecast
        # Remove portfolio-wide signed bias before learning the product error.
        relative = ((actual - base) / scale - (actual.sum() - base.sum()) / scale.sum()).clip(-1, 1)
        history.append(relative)
        ranks.append(order)
    result = panel.loc[panel.month.ge(first)]
    print(sorted((round(100 * error / result.actual.sum(), 6), option)
                 for option, error in losses.items())[:5])
    result.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "archive", "output"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--transitions", action="store_true")
    run(**vars(parser.parse_args()))
