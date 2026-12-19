"""Measure whether prior buyers' activity elsewhere predicts remaining product revenue."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from product_month_start_revenue import build_month, load_sales
from verify_day_seven_target import KEYS, read_panel

PAIR = ["product_id", "customer_id"]
GAINS = (0, 0.25, 0.5, 1)


def buyer_features(lines, issue, products):
    cutoff = issue + pd.Timedelta(days=7)
    history = lines.loc[
        lines.sale_date.between(issue - pd.Timedelta(days=84), issue, inclusive="left")
    ]
    early = lines.loc[lines.sale_date.between(issue, cutoff, inclusive="left")]
    known_pairs = history.groupby(PAIR).revenue.sum().rename("weight").reset_index()
    known_pairs = known_pairs.loc[known_pairs.product_id.isin(products)].copy()
    early_pairs = early[PAIR].drop_duplicates()
    early_count = early_pairs.groupby("customer_id").size()
    bought = pd.MultiIndex.from_frame(known_pairs[PAIR]).isin(pd.MultiIndex.from_frame(early_pairs))
    # A buyer who purchased only this product generates no other-product exposure.
    other = known_pairs.customer_id.map(early_count).fillna(0).to_numpy() > bought
    recent = history.loc[history.sale_date.ge(issue - pd.Timedelta(days=28))]
    visit_count = recent.groupby("customer_id").sale_date.nunique()
    frequent = known_pairs.customer_id.map(visit_count).fillna(0).to_numpy() >= 3
    weight = known_pairs.weight
    known_pairs = known_pairs.assign(
        bought=weight * bought,
        frequent=weight * frequent,
        other_only=weight * (other & ~bought),
        frequent_other_only=weight * (other & ~bought & frequent),
    )
    totals = (
        known_pairs.groupby("product_id")[
            ["weight", "bought", "frequent", "other_only", "frequent_other_only"]
        ]
        .sum()
        .reindex(products, fill_value=0)
    )
    context = np.column_stack(
        (
            np.log1p(totals.weight),
            totals.bought / (1 + totals.weight),
            totals.frequent / (1 + totals.weight),
        )
    )
    exposure = np.column_stack(
        (
            totals.other_only / (1 + totals.weight),
            totals.frequent_other_only / (1 + totals.frequent),
        )
    )
    return context, exposure


def fit_predict(history, current, columns):
    features, target, scale = (np.concatenate(values) for values in zip(*history, strict=True))
    train = xgb.DMatrix(
        features[:, :columns], label=target / scale, weight=scale / np.median(scale), nthread=4
    )
    model = xgb.train(
        {
            "objective": "reg:absoluteerror",
            "max_depth": 3,
            "eta": 0.05,
            "min_child_weight": 20,
            "lambda": 10,
            "nthread": 4,
            "seed": 42,
        },
        train,
        num_boost_round=110,
    )
    features, _, scale = current
    return model.predict(xgb.DMatrix(features[:, :columns], nthread=4)).clip(min=0) * scale


def allocation(prediction, total):
    mass = prediction.sum()
    if mass <= 0:
        return np.full(len(prediction), total / len(prediction))
    return prediction * (total / mass)


def apply_gain(anchor, delta, gain):
    if gain == 0:
        return anchor.copy()
    return allocation(np.maximum(0, anchor + gain * delta), anchor.sum())


def select_gain(selection):
    if selection.month.nunique() != 6 or not np.isfinite(selection.anchor).all():
        raise ValueError("Expected six complete selection months with archived forecasts")
    errors = {
        gain: 100
        * (selection[f"gain_{gain}"] - selection.actual).abs().sum()
        / selection.actual.sum()
        for gain in GAINS
    }
    locked_gain = min(GAINS, key=errors.__getitem__)
    print("Selection WAPE by gain:", errors, "locked gain:", locked_gain, flush=True)
    return locked_gain


def run(sales_path, archive, control_path, output):
    control = read_panel(control_path, "forecast").rename(columns={"forecast": "anchor"})
    first_control = control.month.min()
    selection = pd.read_csv(
        archive, dtype={"product": str}, usecols=[*KEYS, "observed", "actual", "d4_q0_alloc"]
    )
    selection = selection.loc[selection.month.between("2010-12", "2011-05")].rename(
        columns={"d4_q0_alloc": "anchor"}
    )
    panel = pd.concat([selection, control], ignore_index=True).sort_values(KEYS)
    products = control["product"].unique()
    dates = pd.date_range("2009-12-01", pd.Period(control.month.max()).end_time.normalize())
    sales = load_sales(sales_path, products, dates)
    lines = pd.read_csv(
        sales_path,
        usecols=[*PAIR, "sale_date", "revenue"],
        dtype=dict.fromkeys(PAIR, str),
        parse_dates=["sale_date"],
    ).dropna(subset=PAIR)
    history = []
    predictions = []
    for month in pd.period_range("2010-03", control.month.max(), freq="M"):
        if str(month) == first_control:
            locked_gain = select_gain(pd.concat(predictions, ignore_index=True))
        issue = dates.get_loc(month.start_time)
        features, scale, observed, target = build_month(sales, dates, issue, 7)
        context, exposure = buyer_features(lines, month.start_time, products)
        known = np.column_stack((features, context))
        current = (np.column_stack((known, exposure)), target, scale)
        rows = panel.loc[panel.month.eq(str(month))].copy()
        if not rows.empty:
            np.testing.assert_array_equal(rows["product"], products)
            np.testing.assert_allclose(rows.observed, observed, atol=1e-4)
            np.testing.assert_allclose(rows.actual, observed + target, atol=1e-4)
            anchor = rows.anchor.to_numpy() - observed
            base = allocation(fit_predict(history, current, known.shape[1]), anchor.sum())
            candidate = allocation(fit_predict(history, current, current[0].shape[1]), anchor.sum())
            rows["matched_base"] = observed + base
            rows["matched_exposure"] = observed + candidate
            delta = np.clip(candidate - base, -0.25 * anchor, 0.25 * anchor)
            for gain in GAINS:
                rows[f"gain_{gain}"] = observed + apply_gain(anchor, delta, gain)
            predictions.append(rows)
            print(month, flush=True)
        # The target is available for training only after this month closes.
        history.append(current)
    results = pd.concat(predictions, ignore_index=True)
    results["forecast"] = results[f"gain_{locked_gain}"]
    results.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("sales_path", "archive", "control_path", "output"):
        parser.add_argument(field, type=Path)
    run(**vars(parser.parse_args()))
