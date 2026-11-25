"""Backtest product-specific lead-up to recurrent retail calendar events."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from dateutil.easter import easter
from product_month_start_revenue import build_month, load_sales

EVENTS = {
    "christmas": r"CHRISTMAS|XMAS|SANTA|REINDEER|SNOWMAN|ADVENT",
    "halloween": r"HALLOWEEN|SPOOKY|PUMPKIN|WITCH",
    "valentine": r"VALENTINE|SWEETHEART|LOVE HEART",
    "easter": r"EASTER|BUNNY|EASTER EGG",
}


def event_calendar(year):
    return {
        "christmas": pd.Timestamp(year, 12, 25),
        "halloween": pd.Timestamp(year, 10, 31),
        "valentine": pd.Timestamp(year, 2, 14),
        "easter": pd.Timestamp(easter(year)),
    }


def event_features(catalog, daily, dates, start, duration, products, scale):
    cut = start + 7
    date = dates[cut]
    known = catalog[catalog.sale_date.lt(date)].drop_duplicates(
        "product_id", keep="last"
    )
    description = (
        known.set_index("product_id")
        .description.reindex(products)
        .fillna("")
        .str.upper()
    )
    now = event_calendar(date.year)
    previous = event_calendar(date.year - 1)
    next_year = event_calendar(date.year + 1)
    samples = []
    for event, terms in EVENTS.items():
        next_event = now[event] if now[event] >= date else next_year[event]
        age = (next_event - date).days
        marked = description.str.contains(terms, regex=True).to_numpy(dtype=float)
        proximity = np.exp(-age / 45)
        last_event = previous[event] if next_event == now[event] else now[event]
        last_date = last_event - (next_event - date)
        old_start = (last_date - dates[0]).days
        prior_window = np.full(len(products), np.nan)
        if 0 <= old_start and old_start + duration <= cut:
            prior_window = (
                daily[:, old_start : old_start + duration].sum(axis=1) / scale
            )
        samples.extend(
            [
                marked,
                np.full(len(products), proximity),
                marked * proximity,
                prior_window,
                marked * prior_window,
            ]
        )
    return np.column_stack(samples)


def evaluate(sales_path, source, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    catalog = pd.read_csv(
        sales_path,
        usecols=["sale_date", "product_id", "description"],
        parse_dates=["sale_date"],
        dtype={"product_id": str},
    )
    catalog = catalog[catalog.product_id.isin(products)].sort_values(
        "sale_date", kind="stable"
    )
    history = []
    predictions = {}
    for month in pd.period_range("2010-02", rows.month.max(), freq="M"):
        start = dates.get_loc(month.start_time)
        x, scale, known, actual = build_month(sales, dates, start, 7)
        events = event_features(
            catalog,
            sales["revenue"],
            dates,
            start,
            month.days_in_month - 7,
            products,
            scale,
        )
        features = np.column_stack([x, events])
        current = rows.month.eq(str(month))
        if current.any():
            np.testing.assert_allclose(known, rows.loc[current, "observed"], atol=1e-4)
            np.testing.assert_allclose(
                known + actual, rows.loc[current, "actual"], atol=1e-4
            )
            tx, w, y = [np.concatenate(values) for values in zip(*history, strict=True)]
            baseline = rows.loc[current, "forecast"].to_numpy() - known
            anchor = rows.loc[current, "d4_q0_alloc"].to_numpy() - known
            for include in (False, True):
                width = features.shape[1] if include else x.shape[1]
                model = xgb.train(
                    {
                        "objective": "reg:squarederror",
                        "max_depth": 4,
                        "eta": 0.055,
                        "min_child_weight": 300,
                        "seed": 42,
                        "nthread": 3,
                    },
                    xgb.DMatrix(tx[:, :width], label=np.log1p(y), weight=w, nthread=3),
                    110,
                )
                raw = (
                    np.maximum(
                        0,
                        np.expm1(
                            model.predict(xgb.DMatrix(features[:, :width], nthread=3))
                        ),
                    )
                    * scale
                )
                normalized = raw * baseline.sum() / raw.sum()
                for kind, forecast in (
                    ("allocation", normalized),
                    ("blend", (normalized + anchor) / 2),
                ):
                    name = f"events_{include}_{kind}"
                    predictions.setdefault(name, np.empty(len(rows)))[current] = (
                        known + forecast
                    )
            print(month, flush=True)
        history.append((features, scale, actual / scale))
    selection = rows.month.le("2011-05")
    for name, forecast in predictions.items():
        rows[name] = forecast
        error = forecast - rows.actual
        print(
            name,
            *[
                (
                    100 * error[mask].abs().sum() / rows.actual[mask].sum(),
                    100 * error[mask].sum() / rows.actual[mask].sum(),
                )
                for mask in (selection, ~selection)
            ],
        )
    rows.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "source", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
