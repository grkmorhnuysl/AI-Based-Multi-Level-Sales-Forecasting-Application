"""Test conditional purchase amounts in day-zero recurring product revenue."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from month_start_calibration import KEYS, score
from month_start_product_choice import FEATURES, PAIR, fit, load, outcomes, snapshot
from month_start_product_mix import SELECTION_END

AMOUNT_FEATURES = [*FEATURES, "typical", "upper", "recent_ratio", "ledger_max"]


def amount_snapshot(visits, pairs, issue):
    preferences = snapshot(visits, pairs, issue)
    history = pairs.loc[
        pairs.sale_date.between(issue - pd.Timedelta(days=168), issue, inclusive="left")
    ]
    groups = history.groupby(PAIR).revenue
    summary = groups.agg(typical="median", ledger_max="max")
    summary["upper"] = groups.quantile(0.75)
    recent = history.loc[history.sale_date.ge(issue - pd.Timedelta(days=28))]
    summary["recent_mean"] = recent.groupby(PAIR).revenue.mean()
    result = preferences.merge(
        summary, left_on=PAIR, right_index=True, validate="one_to_one"
    )
    result["recent_ratio"] = (
        result.recent_mean.fillna(result.average_revenue) / result.average_revenue
    ).clip(0.05, 20)
    return result


def fit_amount(history, current):
    fields, target, weights = (
        np.concatenate(items) for items in zip(*history[-8:], strict=True)
    )
    train = xgb.DMatrix(fields, label=target, weight=weights, nthread=4)
    live = xgb.DMatrix(current[AMOUNT_FEATURES].to_numpy(dtype=np.float32), nthread=4)
    model = xgb.train(
        {
            "objective": "reg:squarederror",
            "max_depth": 4,
            "min_child_weight": 25,
            "eta": 0.08,
            "nthread": 4,
            "seed": 42,
            "tree_method": "hist",
        },
        train,
        num_boost_round=65,
    )
    return current.average_revenue.to_numpy() * np.exp(model.predict(live).clip(-1, 1))


def adjust(reference, change, rank, limit, gain):
    forecast = np.maximum(
        0, reference + np.where(rank <= limit, change * (gain * 10_000), 0)
    )
    return forecast * reference.sum() / forecast.sum()


def evaluate(source, sales, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        KEYS, ignore_index=True
    )
    if rows.empty or rows.duplicated(KEYS).any():
        raise ValueError("Expected distinct product-month rows")
    products = rows["product"].unique()
    visits, pairs = load(sales, products)
    reference = rows.hurdle_units
    candidates = {"reference": reference.copy()}
    selection_history = []
    amount_history = []
    diagnostics = []
    for month in pd.period_range("2010-06", rows.month.max(), freq="M"):
        issue = month.start_time
        group = rows.loc[rows.month.eq(str(month))]
        current = amount_snapshot(visits, pairs, issue)
        old_value = current.average_revenue.to_numpy()
        if not group.empty:
            np.testing.assert_array_equal(group["product"], products)
            truncated = amount_snapshot(
                visits.loc[visits.sale_date.lt(issue)],
                pairs.loc[pairs.sale_date.lt(issue)],
                issue,
            )
            pd.testing.assert_frame_equal(current, truncated)
            learned_choice = fit(selection_history, current)
            learned_value = fit_amount(amount_history, current)
            expected_visits = (
                current.recent_visits.to_numpy() * issue.days_in_month / 84
            )
            expected_choices = learned_choice * expected_visits
            prior_choices = current.conditional_recent.to_numpy() * expected_visits
            base = group.hurdle_units.to_numpy()
            rank = group.hurdle_units.rank(method="first", ascending=False).to_numpy()
            prior_amount = expected_choices * old_value
            fitted_amount = expected_choices * learned_value
            ratio = fitted_amount.sum() / prior_amount.sum()
            shifts = {
                "amount": fitted_amount - prior_amount,
                "joint": fitted_amount - prior_choices * old_value,
                "shape": fitted_amount / ratio - prior_amount,
                "level": prior_amount * (ratio - 1),
            }
            for kind, delta in shifts.items():
                change = (
                    pd.Series(delta, index=current.index)
                    .groupby(current.product_id)
                    .sum()
                    .reindex(products, fill_value=0)
                    .to_numpy()
                )
                for limit in (481, len(products)):
                    for gain in (0.25, 0.5):
                        key = (kind, limit, gain)
                        if key not in candidates:
                            candidates[key] = reference.copy()
                        candidates[key].loc[group.index] = adjust(
                            base, change, rank, limit, gain
                        )
        number, exposure, revenue = outcomes(visits, pairs, issue, current)
        has_visits = exposure > 0
        purchased = number > 0
        if not group.empty:
            diagnostics.append(
                {
                    "month": str(month),
                    "actual": revenue.sum(),
                    "prior_error": np.abs(revenue - number * old_value).sum(),
                    "learned_error": np.abs(revenue - number * learned_value).sum(),
                    "prior_bias": (number * old_value - revenue).sum(),
                    "learned_bias": (number * learned_value - revenue).sum(),
                }
            )
        selection_history.append(
            (
                current.loc[has_visits, FEATURES].to_numpy(dtype=np.float32),
                number[has_visits] / exposure[has_visits],
                exposure[has_visits],
            )
        )
        typical_value = revenue[purchased] / number[purchased]
        amount_history.append(
            (
                current.loc[purchased, AMOUNT_FEATURES].to_numpy(dtype=np.float32),
                np.log(typical_value / old_value[purchased]).clip(-1.5, 1.5),
                number[purchased] * np.sqrt(old_value[purchased]),
            )
        )
        print(f"Processed {month}", flush=True)
    selection = rows.loc[rows.month.le(SELECTION_END)]
    early_error = (selection.actual_units - selection.hurdle_units).abs()
    winner, best = "reference", 0.0
    for key, forecast in candidates.items():
        values = forecast.loc[selection.index]
        saved = early_error - (selection.actual_units - values).abs()
        gain = saved.sum()
        stable = gain > max(0, saved.groupby(selection.month).sum().max())
        wape, bias = score(selection.actual_units, values)
        print(f"selection {key}: WAPE {wape:.4f}, bias {bias:+.4f}, stable={stable}")
        if stable and gain > best:
            winner, best = key, gain
    diagnostic = pd.DataFrame(diagnostics).set_index("month")
    chosen = candidates[winner]
    for phase, panel in (
        ("selection", selection),
        ("historical", rows.loc[rows.month.gt(SELECTION_END)]),
    ):
        orig, _ = score(panel.actual_units, panel.hurdle_units)
        wape, bias = score(panel.actual_units, chosen.loc[panel.index])
        stats = diagnostic.loc[panel.month.unique()].sum()
        ratio = 100 * stats / stats.actual
        print(
            f"{phase} {winner}: WAPE {orig:.4f} -> {wape:.4f}, bias {bias:+.4f}; "
            f"conditional amount WAPE {ratio.prior_error:.4f} -> {ratio.learned_error:.4f}, "
            f"bias {ratio.prior_bias:+.4f} -> {ratio.learned_bias:+.4f}"
        )
    np.testing.assert_allclose(
        chosen.groupby(rows.month).sum(), reference.groupby(rows.month).sum()
    )
    rows["candidate_units"] = chosen
    rows[[*KEYS, "actual_units", "hurdle_units", "candidate_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
