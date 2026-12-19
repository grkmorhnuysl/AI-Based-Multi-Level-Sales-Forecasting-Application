"""Measure the value of extra training products for a fixed evaluation cohort."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from month_start_calibration import KEYS, score
from month_start_order_components import prepare
from month_start_pooled_mix import load_series
from month_start_product_mix import SELECTION_END


def generate(rows, dates, arrays, requested):
    issues = {dates.get_loc(pd.Timestamp(month + "-01")): month for month in rows.month.unique()}
    origins = sorted(set(range(112, max(issues), 7)) | set(issues))
    samples = []
    projected = []
    within_cohort = np.zeros(len(arrays[0]), dtype=bool)
    within_cohort[requested] = True
    for day in origins:
        horizon = dates[day].days_in_month if day in issues else 28
        x, y, weight, scale, price = prepare(arrays, day, horizon)
        if day in issues:
            month = issues[day]
            group = rows.loc[rows.month.eq(month)].copy()
            old = [entry[1:] for entry in samples if entry[0] <= day]
            train_x, train_y, train_w, observed = (
                np.concatenate(values) for values in zip(*old, strict=True)
            )
            cohort = np.tile(within_cohort, len(old))
            data = xgb.DMatrix(x[requested], nthread=4)
            for name, mask in (
                ("cohort", observed & cohort),
                ("expanded", observed),
            ):
                training = xgb.DMatrix(
                    train_x[mask], label=train_y[mask], weight=train_w[mask], nthread=4
                )
                model = xgb.train(
                    dict(
                        objective="reg:squarederror",
                        max_depth=4,
                        eta=0.06,
                        nthread=4,
                        seed=42,
                        tree_method="hist",
                    ),
                    training,
                    num_boost_round=100,
                )
                predicted = (
                    np.maximum(0, model.predict(data)) * scale[0][requested] * price[requested]
                )
                if predicted.sum() <= 0:
                    raise ValueError("Expected positive total revenue")
                group[name] = predicted * group.returns_units.sum() / predicted.sum()
                print(f"Forecasted {month} {name} using {int(mask.sum())} rows", flush=True)
            projected.append(group)
        observed = arrays[0][:, day] > 0
        samples.append((day + horizon, x, y[:, 0], weight[:, 0], observed))
    return pd.concat(projected, ignore_index=True)


def evaluate(source, sales, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    products = rows["product"].unique()
    if (
        rows.empty
        or rows.duplicated(KEYS).any()
        or not rows.groupby("month").size().eq(len(products)).all()
    ):
        raise ValueError("Expected the same product cohort every month")
    all_products = pd.read_csv(sales, usecols=["product_id"], dtype={"product_id": str})
    catalog = pd.Index(sorted(all_products.product_id.dropna().unique()))
    requested = catalog.get_indexer(products)
    if (requested < 0).any():
        raise ValueError("Forecast products are missing from historical sales")
    dates, arrays = load_series(sales, catalog, enriched=False)
    rows = generate(rows, dates, arrays, requested)
    selection = rows.month.le(SELECTION_END)
    early = rows.loc[selection]
    reference = (early.returns_units - early.actual_units).abs()
    anchor = rows.returns_units
    chosen, best_gain, winner = None, 0, anchor.copy()
    rank = anchor.groupby(rows.month).rank(method="first", ascending=False)
    for scope in ("all", "top481"):
        adjustment = rows.expanded - rows.cohort
        if scope == "top481":
            adjustment = adjustment.where(rank.le(481), 0)
        for weight in (0.25, 0.5):
            forecast = (anchor + weight * adjustment).clip(lower=0)
            forecast *= anchor.groupby(rows.month).transform("sum") / forecast.groupby(
                rows.month
            ).transform("sum")
            gain = reference - (forecast.loc[selection] - early.actual_units).abs()
            robust = gain.sum() > max(0, gain.groupby(early.month).sum().max())
            wape, _ = score(early.actual_units, forecast.loc[selection])
            print(f"selection {scope}/{weight}: WAPE {wape:.4f}, robust {robust}")
            if robust and gain.sum() > best_gain:
                chosen, best_gain, winner = (scope, weight), gain.sum(), forecast
    print(f"Selected on earlier months: {chosen}")
    test = rows.loc[~selection]
    for name, forecast in (("reference", test.returns_units), ("selected", winner.loc[~selection])):
        wape, bias = score(test.actual_units, forecast)
        print(f"historical {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
    rows["expanded_units"] = winner
    rows[[*KEYS, "actual_units", "returns_units", "expanded_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
