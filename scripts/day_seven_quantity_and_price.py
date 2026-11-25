"""Forecast units and unit-price changes separately at the fixed day-seven cutoff."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from day_seven_enriched_quantiles import read_features
from day_seven_forecast_adapter import fit_amount
from day_seven_forecast_increment import COLUMNS, KEYS, apply_delta
from product_month_start_revenue import build_month, load_sales


def known_prices(sales, cutoff):
    units = sales["quantity"]
    cash = sales["revenue"]
    history = units[:, :cutoff].sum(axis=1)
    older = cash[:, :cutoff].sum(axis=1) / np.maximum(1, history)
    recent = slice(max(0, cutoff - 84), cutoff)
    count = units[:, recent].sum(axis=1)
    price = np.divide(cash[:, recent].sum(axis=1), count, out=older, where=count > 0)
    changes = []
    for window in (7, 28, 168):
        span = slice(max(0, cutoff - window), cutoff)
        sold = units[:, span].sum(axis=1)
        average = np.divide(
            cash[:, span].sum(axis=1), sold, out=price.copy(), where=sold > 0
        )
        changes.extend([np.log((average + 0.01) / (price + 0.01)), np.log1p(sold)])
    return price, np.maximum(3, count / 3), np.column_stack(changes)


def fit_price(history, labels, weight, future):
    valid = weight > 0
    estimator = xgb.train(
        {
            "objective": "reg:squarederror",
            "max_depth": 2,
            "eta": 0.055,
            "min_child_weight": 300,
            "nthread": 3,
            "seed": 42,
        },
        xgb.DMatrix(
            history[valid], label=labels[valid], weight=weight[valid], nthread=3
        ),
        80,
    )
    return estimator.predict(xgb.DMatrix(future, nthread=3))


def fit_units(history, target, weight, future, scale, hurdle):
    scoring = xgb.DMatrix(future, nthread=3)
    if not hurdle:
        return fit_amount(history, scoring, target, weight, scale)
    sold = target > 0
    classifier = xgb.train(
        {
            "objective": "binary:logistic",
            "max_depth": 3,
            "eta": 0.055,
            "min_child_weight": 100,
            "nthread": 3,
            "seed": 42,
        },
        xgb.DMatrix(history, label=sold, weight=weight, nthread=3),
        95,
    )
    positive = fit_amount(history[sold], scoring, target[sold], weight[sold], scale)
    return classifier.predict(scoring) * positive


def evaluate(directory, sales_path, incumbent_path, output, hurdle=False):
    panel, controls = read_features(directory)
    price_features = pd.read_csv(
        directory / "day-seven-matched-price-features.csv",
        dtype={"product": str},
        usecols=lambda name: name in KEYS or name.startswith("matched_price_"),
    )
    fields = [column for column in price_features if column not in KEYS]
    panel = panel.merge(price_features, on=KEYS, how="left", validate="one_to_one")
    baseline = pd.read_csv(
        directory / "day-seven-market-price-quantity-adapter.csv",
        dtype={"product": str},
        usecols=KEYS + [COLUMNS[1]],
    )
    panel = panel.merge(baseline, on=KEYS, how="left", validate="one_to_one")
    products = panel["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(panel.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    candidates = {
        kind: np.full(len(panel), np.nan)
        for kind in ("fixed", "learned_half", "learned")
    }
    history = []
    for name, rows in panel.groupby("month"):
        month = pd.Period(name, freq="M")
        start = dates.get_loc(month.start_time)
        cutoff = start + 7
        end = start + month.days_in_month
        common, value_scale, seen, target = build_month(sales, dates, start, 7)
        np.testing.assert_allclose(seen, rows.observed, atol=1e-4)
        np.testing.assert_allclose(seen + target, rows.actual, atol=1e-4)
        price, unit_scale, signals = known_prices(sales, cutoff)
        x = np.column_stack(
            [common, rows[controls], np.log1p(price), np.log1p(unit_scale)]
        )
        px = np.column_stack([x, signals, rows[fields]])
        if len(history) >= 3:
            old_x, old_px, vscale, units, price_change, price_weight = map(
                np.concatenate, zip(*history, strict=True)
            )
            quantity = fit_units(old_x, units, vscale, x, unit_scale, hurdle)
            change = fit_price(old_px, price_change, price_weight, px)
            amount = quantity * price
            base = rows.d4_q0_alloc.to_numpy() - seen
            total = base.sum()
            for label, gain in (("fixed", 0), ("learned_half", 0.5), ("learned", 1)):
                remaining = amount * np.exp(np.clip(change, -0.28, 0.22) * gain)
                remaining *= total / remaining.sum()
                candidates[label][rows.index] = seen + (remaining + base) / 2
            print(month, flush=True)
        realized_units = sales["quantity"][:, cutoff:end].sum(axis=1)
        realized_price = target / np.maximum(1, realized_units)
        label = np.clip(np.log((0.01 + realized_price) / (0.01 + price)), -0.7, 0.7)
        price_weight = np.where(
            (price > 0) & (realized_units > 0), np.minimum(target, 2.5 * value_scale), 0
        )
        history.append(
            (x, px, value_scale, realized_units / unit_scale, label, price_weight)
        )

    selection = panel.month.between("2011-03", "2011-05")
    anchor = panel.loc[selection, COLUMNS[1]].to_numpy()
    actual = panel.loc[selection, "actual"].to_numpy()
    choices = {("current", 0): np.abs(anchor - actual).sum()}
    for name, prediction in candidates.items():
        delta = prediction[selection] - anchor
        for gain in (0.25, 0.5, 1):
            score = np.abs(
                apply_delta(panel[selection], anchor, delta, gain) - actual
            ).sum()
            choices[name, gain] = score
    best, gain = min(choices, key=choices.get)
    for key, score in choices.items():
        print(key, "March-May WAPE", 100 * score / actual.sum())
    print("Selected before control:", best, gain)
    control_mask = panel.month.gt("2011-05")
    control = panel.loc[control_mask, KEYS + ["observed", "actual"]].copy()
    incumbent = pd.read_csv(
        incumbent_path, dtype={"product": str}, usecols=KEYS + ["forecast"]
    )
    control = control.merge(incumbent, on=KEYS, validate="one_to_one", how="left")
    if gain:
        delta = (
            candidates[best][control_mask]
            - panel.loc[control_mask, COLUMNS[1]].to_numpy()
        )
        control["forecast"] = apply_delta(
            control, control.forecast.to_numpy(), delta, gain
        )
    for name, values in candidates.items():
        error = values[control_mask] - control.actual.to_numpy()
        print(
            name,
            "unadjusted control WAPE",
            100 * np.abs(error).sum() / control.actual.sum(),
        )
    control.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("directory", "sales_path", "incumbent_path", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument(
        "--hurdle",
        action="store_true",
        help="Model purchase probability and positive quantity separately",
    )
    evaluate(**vars(parser.parse_args()))
