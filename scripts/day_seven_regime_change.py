"""Detect sustained changes in invoice rates before the seventh-day cutoff."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from invoice_frequency_value_revenue import invoice_counts
from product_month_start_revenue import build_month, load_sales
from scipy.special import gammaln, logsumexp


def posterior(counts, exposure, cutoff):
    start = max(0, cutoff - 84)
    observed = counts[:, start:cutoff] / 2
    length = exposure[start:cutoff]
    whole = observed.sum(axis=1)
    days = length.sum()
    mean = np.maximum(0.03, whole / days)
    prior_days = 14
    alpha = mean * prior_days

    def marginal(events, time):
        return (
            gammaln(alpha + events)
            - gammaln(alpha)
            + alpha * np.log(prior_days)
            - (alpha + events) * np.log(prior_days + time)
        )

    constant = (alpha + whole) / (prior_days + days)
    logs = [marginal(whole, days) + np.log(0.65)]
    rates = [constant]
    for span in (7, 14, 28):
        if span >= len(length):
            continue
        recent = observed[:, -span:].sum(axis=1)
        duration = length[-span:].sum()
        logs.append(
            marginal(whole - recent, days - duration)
            + marginal(recent, duration)
            + np.log(0.35 / 3)
        )
        rates.append((alpha + recent) / (prior_days + duration))
    evidence = np.column_stack(logs)
    probability = np.exp(evidence - logsumexp(evidence, axis=1, keepdims=True))
    rate = np.sum(probability * np.column_stack(rates), axis=1)
    return probability, rate, constant


def evaluate(sales_path, source, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    count = invoice_counts(sales_path, products, dates)
    # Units of business exposure are learned by weekday from known invoices only.
    day = dates.day_of_week.to_numpy()
    history = []
    predictions = {}
    for month in pd.period_range("2010-02", rows.month.max(), freq="M"):
        start = dates.get_loc(month.start_time)
        cutoff = start + 7
        end = start + month.days_in_month
        common, scale, seen, actual = build_month(sales, dates, start, 7)
        business = count[:, :cutoff].sum(axis=0)
        means = np.array([business[day[:cutoff] == i].mean() for i in range(7)])
        exposure = np.maximum(0.1, means[day] / means.mean())
        probability, rate, constant = posterior(count, exposure, cutoff)
        past = slice(max(0, cutoff - 84), cutoff)
        value = sales["revenue"][:, past].sum(axis=1) / np.maximum(
            1, count[:, past].sum(axis=1)
        )
        projected = rate * 2 * value * exposure[cutoff:end].sum()
        features = np.column_stack(
            [
                common,
                1 - probability[:, 0],
                np.log(rate / constant),
                np.log1p(projected / scale),
            ]
        )
        current = rows.month.eq(str(month))
        if current.any():
            np.testing.assert_allclose(seen, rows.loc[current, "observed"], atol=1e-4)
            np.testing.assert_allclose(
                seen + actual, rows.loc[current, "actual"], atol=1e-4
            )
            old, weight, target = [
                np.concatenate(values) for values in zip(*history, strict=True)
            ]
            base = rows.loc[current, "forecast"].to_numpy() - seen
            anchor = rows.loc[current, "d4_q0_alloc"].to_numpy() - seen
            for include in (False, True):
                width = features.shape[1] if include else common.shape[1]
                model = xgb.train(
                    {
                        "objective": "reg:squarederror",
                        "max_depth": 4,
                        "eta": 0.055,
                        "min_child_weight": 300,
                        "nthread": 3,
                        "seed": 42,
                    },
                    xgb.DMatrix(
                        old[:, :width], label=np.log1p(target), weight=weight, nthread=3
                    ),
                    110,
                )
                value = (
                    np.maximum(
                        0,
                        np.expm1(
                            model.predict(xgb.DMatrix(features[:, :width], nthread=3))
                        ),
                    )
                    * scale
                )
                normalized = value * base.sum() / value.sum()
                for tag, pred in (
                    ("allocation", normalized),
                    ("blend", (anchor + normalized) / 2),
                ):
                    name = f"regime_{include}_{tag}"
                    predictions.setdefault(name, np.empty(len(rows)))[current] = (
                        seen + pred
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
