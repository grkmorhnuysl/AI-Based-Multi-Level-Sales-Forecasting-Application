"""Test EUR and USD exchange-rate exposures in the original GBP revenue forecasts."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from product_month_start_revenue import build_month, load_sales

EURO = {
    "Austria",
    "Belgium",
    "Cyprus",
    "EIRE",
    "Finland",
    "France",
    "Germany",
    "Greece",
    "Italy",
    "Malta",
    "Netherlands",
    "Portugal",
    "Spain",
}
USD = {"USA", "United States"}


def exchange_rates(path):
    data = pd.read_csv(path, parse_dates=["observation_date"]).set_index(
        "observation_date"
    )
    data = data[["DEXUSEU", "DEXUSUK"]].dropna().sort_index()
    if not data.index.is_unique or data.le(0).any().any():
        raise ValueError("Expected positive, uniquely dated exchange rates")
    return pd.DataFrame({"euro": data.DEXUSUK / data.DEXUSEU, "usd": data.DEXUSUK})


def currency_features(rates, day):
    # H.10 is weekly. Preserve a ten-calendar-day buffer after the observation.
    eligible = rates.loc[rates.index < day - pd.Timedelta(days=9)]
    if len(eligible) < 45 or day - eligible.index[-1] > pd.Timedelta(days=21):
        raise ValueError(f"Missing exchange-rate coverage at {day.date()}")
    return np.log(eligible.tail(5).mean() / eligible.iloc[-45:-5].mean()).to_numpy()


def foreign_sales(path, products, dates):
    rows = pd.read_csv(
        path,
        usecols=["product_id", "sale_date", "country", "revenue"],
        dtype={"product_id": str},
    )
    output = []
    for zone in (EURO, USD):
        foreign = rows[rows.product_id.isin(products) & rows.country.isin(zone)]
        matrix = (
            foreign.groupby(["product_id", "sale_date"])
            .revenue.sum()
            .unstack(fill_value=0)
            .reindex(index=products, columns=dates.strftime("%Y-%m-%d"), fill_value=0)
        )
        output.append(matrix.to_numpy())
    return output


def evaluate(sales_path, source, rates_path, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    foreign = foreign_sales(sales_path, products, dates)
    rates = exchange_rates(rates_path)
    history = []
    candidates = {}
    for month in pd.period_range("2010-02", rows.month.max(), freq="M"):
        start = dates.get_loc(month.start_time)
        cut = start + 7
        common, scale, known, actual = build_month(sales, dates, start, 7)
        local = []
        history_span = slice(max(0, cut - 84), cut)
        gross = np.maximum(1, sales["revenue"][:, history_span].sum(axis=1))
        for market in foreign:
            local.append(market[:, history_span].sum(axis=1) / gross)
        local = np.column_stack(local)
        changes = currency_features(rates, month.start_time + pd.Timedelta(days=7))
        same = np.column_stack([common, local])
        features = np.column_stack(
            [same, local * changes, np.tile(changes, (len(products), 1))]
        )
        current = rows.month.eq(str(month))
        if current.any():
            np.testing.assert_allclose(known, rows.loc[current, "observed"], atol=1e-4)
            np.testing.assert_allclose(
                known + actual, rows.loc[current, "actual"], atol=1e-4
            )
            old, weight, target = [
                np.concatenate(parts) for parts in zip(*history, strict=True)
            ]
            full = (rows.loc[current, "forecast"].to_numpy() - known).sum()
            anchor = rows.loc[current, "d4_q0_alloc"].to_numpy() - known
            for include in (False, True):
                width = features.shape[1] if include else same.shape[1]
                train = xgb.DMatrix(
                    old[:, :width], label=np.log1p(target), weight=weight, nthread=3
                )
                model = xgb.train(
                    {
                        "objective": "reg:squarederror",
                        "max_depth": 4,
                        "eta": 0.055,
                        "min_child_weight": 300,
                        "nthread": 3,
                        "seed": 42,
                    },
                    train,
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
                predicted = raw * full / raw.sum()
                for label, value in (
                    ("allocated", predicted),
                    ("blend", (predicted + anchor) / 2),
                ):
                    name = f"fx_{include}_{label}"
                    candidates.setdefault(name, np.empty(len(rows)))[current] = (
                        known + value
                    )
            print(month, changes, flush=True)
        history.append((features, scale, actual / scale))
    select = rows.month.le("2011-05")
    for name, forecast in candidates.items():
        rows[name] = forecast
        error = forecast - rows.actual
        print(
            name,
            *[
                (
                    100 * error[mask].abs().sum() / rows.actual[mask].sum(),
                    100 * error[mask].sum() / rows.actual[mask].sum(),
                )
                for mask in (select, ~select)
            ],
        )
    rows.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "source", "rates_path", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
