"""Calibrate monthly revenue concentration with previously closed forecasts."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from month_start_calibration import KEYS, score
from month_start_product_mix import SELECTION_END
from scipy.optimize import linprog, minimize_scalar
from scipy.sparse import csr_matrix, eye, hstack, vstack

RANK_LIMITS = [25, 100, 481]
ANCHOR = "hurdle_units"


def conserve(values, totals):
    return values * (totals / values.sum(axis=-1, keepdims=True))


def power_predict(anchor, power):
    total = anchor.sum(axis=-1, keepdims=True)
    return conserve((anchor / total) ** power, total)


def fitted_power(history, penalty):
    reference = np.stack([sample[0] for sample in history])
    actual = np.stack([sample[1] for sample in history])
    denominator = actual.sum()

    def loss(power):
        error = np.abs(actual - power_predict(reference, power)).sum() / denominator
        return error + penalty * (power - 1) ** 2

    result = minimize_scalar(loss, bounds=(0.8, 1.2), method="bounded")
    if not result.success:
        raise ValueError("Power fitting did not converge")
    return result.x


def band_predict(reference, bands, history, gain):
    factors = np.stack([sample[2] for sample in history])
    ratio = np.median(factors, axis=0).clip(0.6, 1.4)
    adjusted = reference * (1 + gain * (ratio[bands] - 1))
    return conserve(adjusted, reference.sum())


def oracle_band_error(reference, actual, bands, band_totals):
    """Return the best hindsight L1 loss from positive band multipliers."""
    size = len(reference)
    scale = reference.sum()
    by_band = csr_matrix(
        (reference / scale, (np.arange(size), bands)), shape=(size, len(band_totals))
    )
    slack = -eye(size, format="csr")
    result = linprog(
        np.r_[np.zeros(len(band_totals)), np.ones(size)],
        A_ub=vstack(
            [hstack([by_band, slack]), hstack([-by_band, slack])], format="csr"
        ),
        b_ub=np.r_[actual / scale, -actual / scale],
        A_eq=csr_matrix(np.r_[band_totals / scale, np.zeros(size)][None, :]),
        b_eq=[1],
        bounds=(0, None),
        method="highs",
    )
    if not result.success:
        raise ValueError(
            f"Band diagnostic could not solve the budget constraint: {result.message}"
        )
    updated = reference * result.x[: len(band_totals)][bands]
    np.testing.assert_allclose(updated.sum(), scale)
    error = np.abs(updated - actual).sum()
    np.testing.assert_allclose(error, result.fun * scale, rtol=1e-5)
    if error > np.abs(reference - actual).sum() + scale * 1e-6:
        raise ValueError("The feasible reference beat the hindsight solution")
    return error


def generate(rows, with_oracle=False):
    history = []
    candidates = {"reference": rows[ANCHOR].copy()}
    diagnostics = []
    for month, group in rows.groupby("month", sort=True):
        anchor = group[ANCHOR].to_numpy()
        actual = group.actual_units.to_numpy()
        rank = group[ANCHOR].rank(method="first", ascending=False)
        band = np.searchsorted(RANK_LIMITS, rank)
        if len(history) >= 2:
            for label, closed in (("recent", history[-3:]), ("expanding", history)):
                variants = {
                    ("power", 0.05): power_predict(anchor, fitted_power(closed, 0.05)),
                    ("power", 0.20): power_predict(anchor, fitted_power(closed, 0.20)),
                    ("bands", 0.25): band_predict(anchor, band, closed, 0.25),
                    ("bands", 0.50): band_predict(anchor, band, closed, 0.50),
                }
                for tag, projected in variants.items():
                    name = (label, *tag)
                    if name not in candidates:
                        candidates[name] = rows[ANCHOR].copy()
                    candidates[name].loc[group.index] = projected
        bins = len(RANK_LIMITS) + 1
        projected_band = np.bincount(band, weights=anchor, minlength=bins)
        actual_band = np.bincount(band, weights=actual, minlength=bins)
        ratios = np.divide(
            actual_band, projected_band, out=np.ones(bins), where=projected_band > 0
        )
        ratios *= anchor.sum() / actual.sum()
        band_scenario = conserve(anchor * ratios[band], anchor.sum())
        diagnostics.append(
            {
                "month": month,
                "rank_band_error": np.abs(band_scenario - actual).sum(),
                "oracle_band_error": (
                    oracle_band_error(anchor, actual, band, projected_band)
                    if with_oracle
                    else np.nan
                ),
                "top_100_actual_share": actual_band[:2].sum() / actual.sum(),
                "top_100_expected_share": projected_band[:2].sum() / anchor.sum(),
            }
        )
        history.append((anchor, actual, ratios))
    return candidates, pd.DataFrame(diagnostics)


def evaluate(source, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        KEYS, ignore_index=True
    )
    if rows.empty or rows.duplicated(KEYS).any():
        raise ValueError("Expected unique product-month rows")
    data = rows[[ANCHOR, "actual_units"]]
    if not np.isfinite(data).all().all() or data.lt(0).any().any():
        raise ValueError("Expected finite non-negative amounts")
    if rows.groupby("month")[[ANCHOR, "actual_units"]].sum().le(0).any().any():
        raise ValueError("Expected positive portfolio totals")
    selection = rows.loc[rows.month.le(SELECTION_END)]
    earlier, _ = generate(selection)
    default = earlier["reference"]
    error = (default - selection.actual_units).abs()
    eligible = ["reference"]
    scores = {}
    for name, values in earlier.items():
        saved = error - (values - selection.actual_units).abs()
        stable = saved.sum() > max(0, saved.groupby(selection.month).sum().max())
        if stable:
            eligible.append(name)
        wape, bias = score(selection.actual_units, values)
        scores[name] = wape
        print(f"selection {name}: WAPE {wape:.4f}, bias {bias:+.4f}, stable={stable}")
    chosen = min(eligible, key=scores.get)
    options, diagnostic = generate(rows, with_oracle=True)
    for name, values in options.items():
        pd.testing.assert_series_equal(values.loc[selection.index], earlier[name])
        np.testing.assert_allclose(
            values.groupby(rows.month).sum(), rows[ANCHOR].groupby(rows.month).sum()
        )
    for month, group in rows.groupby("month"):
        altered = rows.loc[rows.month.le(month)].copy()
        altered.loc[group.index, "actual_units"] *= 2
        causal, _ = generate(altered)
        for name, values in causal.items():
            pd.testing.assert_series_equal(
                values.loc[group.index], options[name].loc[group.index]
            )
    historical = rows.loc[rows.month.gt(SELECTION_END)]
    for name in dict.fromkeys(("reference", chosen)):
        wape, bias = score(historical.actual_units, options[name].loc[historical.index])
        print(f"historical {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
    for phase, panel in (("selection", selection), ("historical", historical)):
        result = diagnostic.loc[diagnostic.month.isin(panel.month)]
        wape = 100 * result.rank_band_error.sum() / panel.actual_units.sum()
        oracle = 100 * result.oracle_band_error.sum() / panel.actual_units.sum()
        shares = result[["top_100_actual_share", "top_100_expected_share"]].mean() * 100
        print(
            f"{phase} hindsight band WAPE {wape:.4f}, best band WAPE {oracle:.4f}, "
            f"mean top 100 shares {shares.round(3).to_dict()}"
        )
    rows["candidate_units"] = options[chosen]
    rows[[*KEYS, "actual_units", ANCHOR, "candidate_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    evaluate(**vars(parser.parse_args()))
