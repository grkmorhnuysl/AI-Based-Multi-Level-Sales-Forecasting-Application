"""Evaluate month-start product mix rules while holding portfolio revenue fixed."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from month_start_calibration import KEYS, score

SELECTION_END = "2011-05"
REVENUE_SCALE = 10_000


def load_history(path, products):
    sales = pd.read_csv(
        path, usecols=["sale_date", "product_id", "revenue"], dtype={"product_id": str}
    )
    sales = sales.loc[sales.product_id.isin(products)].assign(
        month=lambda data: data.sale_date.str[:7]
    )
    return (
        sales.pivot_table(
            index="product_id", columns="month", values="revenue", aggfunc="sum", fill_value=0
        ).reindex(index=products, fill_value=0)
        * REVENUE_SCALE
    )


def normalize(values, total):
    return values * (total / values.sum()) if values.sum() else values


def rules(history):
    shares = history / history.sum(axis=0).clip(lower=1)
    recent = shares.iloc[:, -3:]
    past_year = shares.iloc[:, -12]
    comparison = shares.iloc[:, -15:-12] if shares.shape[1] >= 15 else shares.iloc[:, :3]
    typical = shares.iloc[:, -12:].mean(axis=1)
    level = recent.mean(axis=1)
    median = shares.iloc[:, -6:].median(axis=1)
    stable = 0.5 * (level + median)
    recent_change = (level + 2 * typical) / (comparison.mean(axis=1) + 2 * typical).replace(
        0, np.nan
    )
    growth = recent_change.fillna(1).clip(0.35, 3)
    season = (past_year + typical) / (comparison.mean(axis=1) + typical).replace(0, np.nan)
    return {
        "recent_mean": level,
        "recent_robust": stable,
        "recent_season": stable * season.fillna(1).clip(0.25, 4),
        "seasonal_growth": (past_year + 0.5 * typical) * growth,
        "seasonal_growth_robust": (past_year + 2 * typical) * growth,
    }


def make_predictions(rows, history):
    forecasts = {}
    for month, group in rows.groupby("month", sort=True):
        past = history.loc[group.index, history.columns < month]
        if past.shape[1] < 12:
            raise ValueError("Expected at least twelve full months before every issue")
        reference = group.calibrated_units
        top = reference.rank(ascending=False, method="first").le(100)
        month_predictions = {"reference": reference}
        for strategy, alternative in rules(past).items():
            for part, mask in (
                ("all", reference.notna()),
                ("top100", top),
                ("high_volume", group.high_volume.eq(1)),
            ):
                anchor = reference.loc[mask]
                new = normalize(alternative.loc[mask], anchor.sum())
                if not new.sum():
                    new = anchor
                for weight in (0.25, 0.5, 1.0):
                    prediction = reference.copy()
                    prediction.loc[mask] = (1 - weight) * anchor + weight * new
                    month_predictions[f"{strategy}:{part}:{weight}"] = prediction
        forecasts[month] = pd.DataFrame(month_predictions).reset_index(drop=True)
    return pd.concat(forecasts.values(), ignore_index=True)


def evaluate(source, sales, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    if rows.duplicated(KEYS).any() or rows.empty:
        raise ValueError("Expected unique product-month rows")
    rows = rows.set_index("product")
    history = load_history(sales, rows.index.unique())
    selection = rows.month.le(SELECTION_END).to_numpy()
    selection_rows = rows.loc[selection]
    predictions = make_predictions(selection_rows, history)
    selection_actual = selection_rows.actual_units.reset_index(drop=True)
    scores = {name: score(selection_actual, predictions[name]) for name in predictions}
    chosen = min(scores, key=scores.get)
    for name, (wape, bias) in sorted(scores.items(), key=lambda item: item[1])[:8]:
        print(f"selection {name}: WAPE {wape:.4f} bias {bias:+.4f}")
    print(f"Selected: {chosen}")
    test_rows = rows.loc[~selection]
    test = make_predictions(test_rows, history)
    actual = test_rows.actual_units.reset_index(drop=True)
    for name in dict.fromkeys(["reference", chosen]):
        wape, bias = score(actual, test[name])
        print(f"historical {name}: WAPE {wape:.4f} bias {bias:+.4f}")
    result = rows.reset_index()
    result["candidate_units"] = pd.concat([predictions[chosen], test[chosen]], ignore_index=True)
    result[[*KEYS, "actual_units", "calibrated_units", "candidate_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
