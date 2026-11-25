"""Learn product allocation and remaining revenue from prior seven-day month starts."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb


def load_sales(path, products, dates):
    frame = pd.read_csv(
        path,
        usecols=[
            "sale_date",
            "product_id",
            "revenue",
            "quantity",
            "country",
            "customer_id",
        ],
        dtype={"product_id": str},
    )
    frame = frame[frame.product_id.isin(products)].assign(
        domestic=lambda rows: rows.revenue.where(rows.country.eq("United Kingdom"), 0),
        anonymous=lambda rows: rows.revenue.where(rows.customer_id.isna(), 0),
    )
    grouped = frame.groupby(["product_id", "sale_date"]).agg(
        revenue=("revenue", "sum"),
        quantity=("quantity", "sum"),
        domestic=("domestic", "sum"),
        anonymous=("anonymous", "sum"),
        lines=("revenue", "size"),
        biggest_line=("revenue", "max"),
    )
    return {
        column: grouped[column]
        .unstack(fill_value=0)
        .reindex(index=products, columns=dates.strftime("%Y-%m-%d"), fill_value=0)
        .to_numpy()
        for column in grouped
    }


def build_month(sales, dates, issue, days):
    cutoff = issue + days
    end = issue + dates[issue].days_in_month
    revenue = sales["revenue"]
    early = revenue[:, issue:cutoff].sum(axis=1)
    scale = np.maximum(10, revenue[:, max(0, cutoff - 84) : cutoff].sum(axis=1) / 3)
    columns = [np.log(scale), np.log1p(early), early / scale]
    for start, stop in (
        (issue, cutoff),
        (issue - 7, issue),
        (cutoff - 14, cutoff),
        (cutoff - 28, cutoff),
        (cutoff - 56, cutoff),
        (cutoff - 84, cutoff),
        (cutoff - 168, cutoff),
    ):
        start = max(0, start)
        total = revenue[:, start:stop].sum(axis=1)
        columns.extend(
            (
                total / scale,
                (revenue[:, start:stop] > 0).mean(axis=1),
                np.log1p(total.sum()) * np.ones(len(scale)),
            )
        )
        for name in ("quantity", "lines", "biggest_line", "domestic", "anonymous"):
            amount = sales[name][:, start:stop].sum(axis=1)
            columns.append(
                np.log1p(amount)
                if name in ("quantity", "lines")
                else amount / (1 + total)
            )
        if "return_value" in sales:
            for name in ("return_value", "return_lines", "return_units"):
                columns.append(np.log1p(sales[name][:, start:stop].sum(axis=1)))
    period = dates[issue].to_period("M")
    prior_months = []
    for lag in range(1, min(12, period.ordinal - dates[0].to_period("M").ordinal) + 1):
        prior = period - lag
        first = dates.get_loc(prior.start_time)
        split = first + days
        last = first + prior.days_in_month
        prior_months.append(revenue[:, split:last].sum(axis=1))
    monthly = np.column_stack(prior_months)
    for length in (1, 2, 3, 6, 12):
        prior = monthly[:, :length]
        columns.extend(
            (np.mean(prior, axis=1) / scale, np.median(prior, axis=1) / scale)
        )
    columns.append(
        monthly[:, 11] / scale
        if monthly.shape[1] == 12
        else np.full(len(scale), np.nan)
    )
    target = revenue[:, cutoff:end].sum(axis=1)
    return np.column_stack(columns), scale, early, target


def evaluate(
    sales_path, refresh, output, quantity=False, returns=None, expanded_training=False
):
    rows = pd.read_csv(refresh, dtype={"product": str})
    rows = rows[rows.observed_days.eq(7)].sort_values(
        ["month", "product"], ignore_index=True
    )
    cohort = pd.Index(sorted(rows["product"].unique()))
    products = cohort
    if expanded_training:
        sold = pd.read_csv(
            sales_path, usecols=["product_id"], dtype={"product_id": str}
        )
        products = cohort.union(
            pd.Index(sold.product_id.dropna().unique())
        ).sort_values()
    scored = products.get_indexer(cohort)
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    if returns is not None:
        returned = pd.read_csv(returns, dtype={"product_id": str}).set_index(
            ["product_id", "sale_date"]
        )
        if not returned.index.is_unique:
            raise ValueError("Expected one return summary per product and date")
        for name in ("return_value", "return_lines", "return_units"):
            sales[name] = (
                returned[name]
                .unstack(fill_value=0)
                .reindex(
                    index=products, columns=dates.strftime("%Y-%m-%d"), fill_value=0
                )
                .to_numpy()
            )
    periods = pd.period_range("2010-02", rows.month.max(), freq="M")
    examples = {}
    available_for_fit = {}
    for period in periods:
        issue = dates.get_loc(period.start_time)
        features, scale, observed, revenue = build_month(sales, dates, issue, 7)
        cutoff = issue + 7
        end = issue + period.days_in_month
        known = slice(max(0, cutoff - 84), cutoff)
        recent_units = sales["quantity"][:, known].sum(axis=1)
        recent_money = sales["revenue"][:, known].sum(axis=1)
        long_units = sales["quantity"][:, :cutoff].sum(axis=1)
        long_money = sales["revenue"][:, :cutoff].sum(axis=1)
        price = np.divide(
            recent_money,
            recent_units,
            out=long_money / np.maximum(1, long_units),
            where=recent_units > 0,
        )
        units = sales["quantity"][:, cutoff:end].sum(axis=1)
        examples[str(period)] = (features, scale, observed, revenue, units, price)
        if expanded_training:
            available_for_fit[str(period)] = (long_units > 0) | products.isin(cohort)
    for month, group in rows.groupby("month"):
        if not group["product"].tolist() == cohort.tolist():
            raise ValueError("Expected the same evaluation cohort in each month")
        train = [file for key, file in examples.items() if key < month]
        if expanded_training:
            train = [
                tuple(values[available_for_fit[key]] for values in example)
                for key, example in examples.items()
                if key < month
            ]
        train_x, scale, _, target, units, price = [
            np.concatenate(parts) for parts in zip(*train, strict=True)
        ]
        test_x, test_scale, observed, remainder, _, test_price = (
            values[scored] for values in examples[month]
        )
        if quantity:
            target = units * price
            test_x = np.column_stack([test_x, np.log1p(test_price)])
            train_x = np.column_stack([train_x, np.log1p(price)])
        np.testing.assert_allclose(observed + remainder, group.actual, atol=1e-4)
        baseline_remaining = group.forecast.to_numpy() - observed
        rows.loc[group.index, "observed"] = observed
        for depth, quantile in ((2, 0.5), (4, 0.5), (4, 0.65), (6, 0.5), (4, 0)):
            params = {
                "objective": "reg:quantileerror",
                "quantile_alpha": quantile,
                "max_depth": depth,
                "eta": 0.07,
                "nthread": 4,
                "seed": 42,
            }
            labels = target / scale
            if quantile == 0:
                params = {
                    key: value
                    for key, value in params.items()
                    if key != "quantile_alpha"
                }
                params["objective"] = "reg:squarederror"
                labels = np.log1p(labels)
            model = xgb.train(
                params, xgb.DMatrix(train_x, label=labels, weight=scale, nthread=4), 100
            )
            raw = model.predict(xgb.DMatrix(test_x, nthread=4))
            if quantile == 0:
                raw = np.expm1(raw)
            raw = np.maximum(raw, 0) * test_scale
            prefix = f"d{depth}_q{quantile}"
            rows.loc[group.index, prefix] = raw + observed
            rows.loc[group.index, prefix + "_alloc"] = (
                raw * baseline_remaining.sum() / raw.sum() + observed
            )
        print(month, flush=True)
    rows.to_csv(output, index=False, mode="x")
    selection = rows.month <= "2011-05"
    for name in rows.columns[7:]:
        for fraction in (0.5, 1):
            error = rows[name] * fraction + rows.forecast * (1 - fraction) - rows.actual
            print(
                name,
                fraction,
                *[
                    (
                        100 * error[mask].abs().sum() / rows.actual[mask].sum(),
                        100 * error[mask].sum() / rows.actual[mask].sum(),
                    )
                    for mask in (selection, ~selection)
                ],
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("sales_path", "refresh", "output"):
        parser.add_argument(argument, type=Path)
    parser.add_argument("--quantity", action="store_true")
    parser.add_argument("--returns", type=Path)
    parser.add_argument("--expanded-training", action="store_true")
    evaluate(**vars(parser.parse_args()))
