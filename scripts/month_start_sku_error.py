"""Estimate product share corrections from previously closed month-start backtests."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from month_start_calibration import KEYS, score
from month_start_product_mix import SELECTION_END
from scipy.stats import spearmanr

SCOPES = (100, 481, 2403)
GAINS = (0.25, 0.5)


def effects(history, history_bands, band):
    recent = np.stack(history[-4:])
    center = np.median(recent, axis=0)
    agreement = np.mean(np.sign(recent) == np.sign(center), axis=0)
    shrinkage = len(recent) / (len(recent) + 2)
    previous = np.stack(history[:-1])
    next_error = np.stack(history[1:])
    bands = np.stack(history_bands[1:])
    slopes = np.zeros(len(SCOPES))
    for index in range(len(SCOPES)):
        mask = bands == index
        x = previous[mask]
        slopes[index] = np.clip((x @ next_error[mask]) / (50 + x @ x), -0.5, 0.5)
    return {
        "median": center * shrinkage,
        "agreement": np.where(agreement >= 0.75, center * shrinkage, 0),
        "transition": history[-1] * slopes[band],
    }


def generate(rows):
    candidates = {"reference": rows.hurdle_units.copy()}
    history = []
    history_bands = []
    correlations = {}
    eligible_months = []
    products = rows.loc[rows.month.eq(rows.month.min()), "product"]
    for month, group in rows.groupby("month", sort=True):
        np.testing.assert_array_equal(group["product"], products)
        reference = group.hurdle_units.to_numpy()
        scale = np.maximum(100 * 10_000, reference)
        rank = group.hurdle_units.rank(method="first", ascending=False).to_numpy()
        band = np.searchsorted(SCOPES, rank)
        if len(history) >= 2:
            eligible_months.append(month)
            for kind, correction in effects(history, history_bands, band).items():
                for scope in SCOPES:
                    active = rank <= scope
                    budget = reference[active].sum()
                    delta = correction[active] * scale[active]
                    for gain in GAINS:
                        updated = np.maximum(0, reference[active] + gain * delta)
                        name = (kind, scope, gain)
                        if name not in candidates:
                            candidates[name] = rows.hurdle_units.copy()
                        if updated.sum() > 0:
                            candidates[name].loc[group.index[active]] = (
                                updated * budget / updated.sum()
                            )
        actual = group.actual_units.to_numpy()
        relative = (actual * (reference.sum() / actual.sum()) - reference) / scale
        if history:
            active = rank <= 481
            correlations[month] = float(
                spearmanr(history[-1][active], relative.clip(-1, 1)[active]).statistic
            )
        history.append(relative.clip(-1, 1))
        history_bands.append(band)
    return candidates, eligible_months, correlations


def select(rows, choices, eligible):
    selection = rows.loc[rows.month.isin(eligible) & rows.month.le(SELECTION_END)]
    if selection.month.nunique() < 3:
        raise ValueError("Expected at least three eligible selection months")
    reference = choices["reference"]
    metrics = {}
    for option, forecast in choices.items():
        wape, bias = score(selection.actual_units, forecast.loc[selection.index])
        stable = True
        for indices in selection.groupby("month").groups.values():
            remaining = selection.drop(index=indices)
            alternate = score(remaining.actual_units, forecast.loc[remaining.index])[0]
            original = score(remaining.actual_units, reference.loc[remaining.index])[0]
            stable &= alternate < original
        metrics[option] = wape, bias, stable
    for option, (wape, bias, stable) in sorted(metrics.items(), key=lambda x: x[1])[:6]:
        print(f"selection {option}: WAPE {wape:.4f}, bias {bias:+.4f}, stable={stable}")
    qualified = ["reference", *(option for option in metrics if metrics[option][2])]
    return min(qualified, key=lambda option: metrics[option][0])


def evaluate(source, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        KEYS, ignore_index=True
    )
    if rows.empty or rows.duplicated(KEYS).any():
        raise ValueError("Expected distinct product-month rows")
    cols = ["hurdle_units", "actual_units"]
    if not np.isfinite(rows[cols]).all().all() or rows[cols].lt(0).any().any():
        raise ValueError("Expected finite non-negative revenues")
    if rows["product"].nunique() != SCOPES[-1]:
        raise ValueError("Expected the fixed 2,403-product cohort")
    selection = rows.loc[rows.month.le(SELECTION_END)]
    early, eligible, _ = generate(selection)
    chosen = select(selection, early, eligible)
    forecasts, _, correlations = generate(rows)
    for key, values in forecasts.items():
        pd.testing.assert_series_equal(values.loc[selection.index], early[key])
        np.testing.assert_allclose(
            values.groupby(rows.month).sum(),
            rows.hurdle_units.groupby(rows.month).sum(),
        )
    # Recompute each issue after replacing every still-open outcome.
    for month, group in rows.groupby("month"):
        altered = rows.loc[rows.month.le(month)].copy()
        altered.loc[group.index, "actual_units"] = group.actual_units.iloc[
            ::-1
        ].to_numpy()
        isolated, _, _ = generate(altered)
        for key, series in isolated.items():
            pd.testing.assert_series_equal(
                series.loc[group.index], forecasts[key].loc[group.index]
            )
    historical = rows.loc[rows.month.gt(SELECTION_END)]
    print(
        "Adjacent Spearman, top 481:", {m: round(r, 4) for m, r in correlations.items()}
    )
    for option in dict.fromkeys(("reference", chosen)):
        wape, bias = score(
            historical.actual_units, forecasts[option].loc[historical.index]
        )
        print(f"historical {option}: WAPE {wape:.4f}, bias {bias:+.4f}")
    rows["candidate_units"] = forecasts[chosen]
    rows[[*KEYS, "actual_units", "hurdle_units", "candidate_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    evaluate(**vars(parser.parse_args()))
