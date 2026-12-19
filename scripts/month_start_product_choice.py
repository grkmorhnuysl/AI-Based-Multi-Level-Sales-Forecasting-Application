"""Backtest repeat product choice conditional on a customer shopping day."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from month_start_calibration import KEYS, score
from month_start_product_mix import SELECTION_END

PAIR = ["customer_id", "product_id"]
FEATURES = [
    "visits",
    "recent_visits",
    "product_days",
    "recent_product_days",
    "activity_age",
    "product_age",
    "conditional_history",
    "conditional_recent",
    "average_revenue",
    "month_sin",
    "month_cos",
]


def load(sales, products):
    fields = ["sale_date", *PAIR, "revenue"]
    lines = pd.read_csv(
        sales,
        usecols=fields,
        dtype={key: str for key in PAIR},
        parse_dates=["sale_date"],
    ).dropna(subset=["customer_id"])
    visits = lines[["customer_id", "sale_date"]].drop_duplicates()
    pairs = (
        lines.loc[lines.product_id.isin(products)]
        .groupby([*PAIR, "sale_date"], as_index=False)
        .revenue.sum()
    )
    return visits, pairs


def snapshot(visits, pairs, issue):
    window = issue - pd.Timedelta(days=168)
    half = issue - pd.Timedelta(days=84)
    customers = visits.loc[visits.sale_date.between(window, issue, inclusive="left")]
    buyers = (
        customers.assign(recent=customers.sale_date.ge(half))
        .groupby("customer_id")
        .agg(
            visits=("sale_date", "size"),
            recent_visits=("recent", "sum"),
            last=("sale_date", "max"),
        )
    )
    buyers = buyers.loc[buyers.recent_visits.gt(0) & buyers.visits.ge(2)].copy()
    buyers["activity_age"] = (issue - buyers.pop("last")).dt.days
    past = pairs.loc[pairs.sale_date.between(window, issue, inclusive="left")]
    preferences = (
        past.assign(recent=past.sale_date.ge(half))
        .groupby(PAIR, as_index=False)
        .agg(
            product_days=("sale_date", "size"),
            recent_product_days=("recent", "sum"),
            last=("sale_date", "max"),
            average_revenue=("revenue", "mean"),
        )
        .merge(buyers, left_on="customer_id", right_index=True, validate="many_to_one")
    )
    preferences["product_age"] = (issue - preferences.pop("last")).dt.days
    preferences["conditional_history"] = preferences.product_days / preferences.visits
    preferences["conditional_recent"] = (
        preferences.recent_product_days + preferences.conditional_history * 2
    ) / (preferences.recent_visits + 2)
    preferences["month_sin"] = np.sin(2 * np.pi * issue.month / 12)
    preferences["month_cos"] = np.cos(2 * np.pi * issue.month / 12)
    return preferences


def outcomes(visits, pairs, issue, preferences):
    end = issue + pd.offsets.MonthBegin(1)
    activity = visits.loc[visits.sale_date.between(issue, end, inclusive="left")]
    exposures = activity.groupby("customer_id").size()
    sold = pairs.loc[pairs.sale_date.between(issue, end, inclusive="left")]
    index = pd.MultiIndex.from_frame(preferences[PAIR])
    realized = (
        sold.groupby(PAIR).revenue.agg(["size", "sum"]).reindex(index, fill_value=0)
    )
    days = preferences.customer_id.map(exposures).fillna(0).to_numpy()
    return realized["size"].to_numpy(), days, realized["sum"].to_numpy()


def fit(history, current):
    fields, target, weights = (
        np.concatenate(items) for items in zip(*history[-8:], strict=True)
    )
    training = xgb.DMatrix(fields, label=target, weight=weights, nthread=4)
    live = xgb.DMatrix(current[FEATURES].to_numpy(dtype=np.float32), nthread=4)
    model = xgb.train(
        {
            "objective": "binary:logistic",
            "max_depth": 4,
            "min_child_weight": 30,
            "eta": 0.08,
            "nthread": 4,
            "seed": 42,
            "tree_method": "hist",
        },
        training,
        num_boost_round=65,
    )
    return model.predict(live).astype(float)


def report(rows, phase, reference, forecast, diagnostics):
    first, _ = score(rows.actual_units, reference.loc[rows.index])
    wape, bias = score(rows.actual_units, forecast.loc[rows.index])
    total = diagnostics.loc[rows.month.unique()].sum()
    print(
        f"{phase}: WAPE {first:.4f} -> {wape:.4f}, bias {bias:+.4f}; "
        f"conditional Brier {total.simple_loss / total.exposure:.5f} -> "
        f"{total.learned_loss / total.exposure:.5f}, "
        f"hindsight WAPE (counts) {100 * total.count_error / rows.actual_units.sum():.4f}, "
        f"(revenue) {100 * total.revenue_error / rows.actual_units.sum():.4f}"
    )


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
    history = []
    diagnostic = []
    for month in pd.period_range("2010-06", rows.month.max(), freq="M"):
        issue = month.start_time
        group = rows.loc[rows.month.eq(str(month))]
        current = snapshot(visits, pairs, issue)
        if not group.empty:
            np.testing.assert_array_equal(group["product"], products)
            truncated = snapshot(
                visits.loc[visits.sale_date.lt(issue)],
                pairs.loc[pairs.sale_date.lt(issue)],
                issue,
            )
            pd.testing.assert_frame_equal(current, truncated)
            forecast = fit(history, current)
            base = group.hurdle_units.to_numpy()
            rank = group.hurdle_units.rank(method="first", ascending=False).to_numpy()
            expected_visits = current.recent_visits * issue.days_in_month / 84
            base_frequency = expected_visits * current.conditional_recent
            expected_choice = forecast * expected_visits
            change = (expected_choice - base_frequency) * current.average_revenue
            shift = (
                change.groupby(current.product_id)
                .sum()
                .reindex(products, fill_value=0)
                .to_numpy()
            )
            for count in (481, len(products)):
                for weight in (0.25, 0.5):
                    adjusted = np.maximum(
                        0, base + np.where(rank <= count, 10_000 * weight * shift, 0)
                    )
                    name = (count, weight)
                    if name not in candidates:
                        candidates[name] = reference.copy()
                    candidates[name].loc[group.index] = (
                        adjusted * base.sum() / adjusted.sum()
                    )
        count, exposure, revenue = outcomes(visits, pairs, issue, current)
        active = exposure > 0
        share = count[active] / exposure[active]
        if not group.empty:
            # Realized selections are used only below, after the live forecast.
            expected_value = base_frequency * current.average_revenue
            scenarios = {
                "count": count * current.average_revenue,
                "revenue": revenue,
            }
            errors = {}
            for name, value in scenarios.items():
                ideal = (
                    (value - expected_value)
                    .groupby(current.product_id)
                    .sum()
                    .reindex(products, fill_value=0)
                    .to_numpy()
                )
                oracle = np.maximum(0, base + 10_000 * ideal)
                oracle *= base.sum() / oracle.sum()
                errors[f"{name}_error"] = np.abs(
                    oracle - group.actual_units.to_numpy()
                ).sum()
            simple = current.conditional_recent.to_numpy()[active]
            learned = forecast[active]
            yes = count[active]
            no = exposure[active] - yes
            diagnostic.append(
                {
                    "month": str(month),
                    "simple_loss": float(
                        np.sum(yes * (1 - simple) ** 2 + no * simple**2)
                    ),
                    "learned_loss": float(
                        np.sum(yes * (1 - learned) ** 2 + no * learned**2)
                    ),
                    "exposure": exposure[active].sum(),
                    **errors,
                }
            )
        history.append(
            (
                current.loc[active, FEATURES].to_numpy(dtype=np.float32),
                share,
                exposure[active],
            )
        )
        print(f"Processed {month}", flush=True)
    selection = rows.loc[rows.month.le(SELECTION_END)]
    base_error = (selection.actual_units - selection.hurdle_units).abs()
    winner, best = "reference", 0
    for key, values in candidates.items():
        saved = (
            base_error - (selection.actual_units - values.loc[selection.index]).abs()
        )
        stable = saved.sum() > max(0, saved.groupby(selection.month).sum().max())
        wape, bias = score(selection.actual_units, values.loc[selection.index])
        print(f"selection {key}: WAPE {wape:.4f}, bias {bias:+.4f}, stable={stable}")
        if stable and saved.sum() > best:
            winner, best = key, saved.sum()
    print(f"Selected: {winner}")
    chosen = candidates[winner]
    diagnostics = pd.DataFrame(diagnostic).set_index("month")
    report(selection, "selection", reference, chosen, diagnostics)
    report(
        rows.loc[rows.month.gt(SELECTION_END)],
        "historical",
        reference,
        chosen,
        diagnostics,
    )
    rows["candidate_units"] = chosen
    np.testing.assert_allclose(
        chosen.groupby(rows.month).sum(), reference.groupby(rows.month).sum()
    )
    rows[[*KEYS, "actual_units", "hurdle_units", "candidate_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
