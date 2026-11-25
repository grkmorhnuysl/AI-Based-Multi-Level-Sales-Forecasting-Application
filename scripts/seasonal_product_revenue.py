"""Backtest seasonal and recent product forecasts against the frozen monthly reference."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def score(pred, actual):
    error = pred - actual
    return np.array([abs(error).sum(), error.sum()]) * 100 / actual.sum()


def candidates(history, month):
    recent = history[:, -3:]
    year = history[:, -12]
    # Borrow the relative volume change from comparable recent closed months.
    recent_weights = np.array([0.2, 0.3, 0.5])
    level = recent @ recent_weights
    neighbors = history[:, -12:-9].mean(axis=1)
    if history.shape[1] >= 15:
        prior = history[:, -15:-12] @ recent_weights
        neighbors = (neighbors + prior) / 2
    else:
        prior = neighbors
    cohort_growth = level.sum() / max(1, neighbors.sum())
    yield "recent", level
    yield "median_3", np.median(recent, axis=1)
    yield "recent_one", recent[:, -1]
    yield "year_ago", year
    for prior_level_name, prior_level in [("near", neighbors), ("before", prior)]:
        cohort_ratio = year.sum() / max(1, prior_level.sum())
        for regularization in (50, 250, 1000):
            growth = (level + regularization * cohort_growth) / (
                prior_level + regularization
            )
            season = (year + regularization * cohort_ratio) / (
                prior_level + regularization
            )
            yield f"scaled_yoy_{prior_level_name}_{regularization}", year * growth
            yield (
                f"season_{prior_level_name}_{regularization}",
                level * np.clip(season, 0.2, 5) ** 0.5,
            )
    for span in (2, 3, 4, 6, 9, 12):
        tail = history[:, -span:]
        yield f"mean_{span}", tail.mean(axis=1)
        yield f"median_{span}", np.median(tail, axis=1)


def evaluate(sales, selection, control):
    rows = pd.concat(
        [pd.read_csv(p, dtype={"product": str}) for p in (selection, control)]
    )
    rows = rows.sort_values(["month", "product"], ignore_index=True)
    products = rows["product"].drop_duplicates()
    frame = pd.read_csv(
        sales, usecols=["sale_date", "product_id", "revenue"], dtype={"product_id": str}
    )
    frame = frame[frame.product_id.isin(products)]
    monthly = (
        frame.assign(month=frame.sale_date.str[:7])
        .groupby(["product_id", "month"])
        .revenue.sum()
        .unstack(fill_value=0)
        .reindex(products)
    )
    reference = rows.forecast_units.to_numpy() / 10000
    actual = rows.actual_units.to_numpy() / 10000
    selection_mask = rows.month <= "2011-05"
    predictions = {}
    for month, group in rows.groupby("month"):
        history = monthly.loc[:, monthly.columns < month].to_numpy()
        for name, pred in candidates(history, month):
            if name not in predictions:
                predictions[name] = np.empty(len(rows))
            predictions[name][group.index] = pred
    results = []
    for name, prediction in predictions.items():
        factor = actual[selection_mask].sum() / prediction[selection_mask].sum()
        for blend in (0.25, 0.5, 0.75, 1):
            pred = (1 - blend) * reference + blend * prediction * factor
            val = score(pred[selection_mask], actual[selection_mask])
            results.append((val[0], name, blend, pred))
    for val, name, blend, pred in sorted(results, key=lambda result: result[0])[:10]:
        control_score = score(pred[~selection_mask], actual[~selection_mask])
        print(name, blend, round(val, 3), control_score)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("sales", "selection", "control"):
        parser.add_argument(argument, type=Path)
    evaluate(**vars(parser.parse_args()))
