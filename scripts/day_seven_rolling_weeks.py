"""Train on rolling closed weeks and evaluate the original day-seven monthly target."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from invoice_frequency_value_revenue import invoice_counts
from product_month_start_revenue import load_sales


def weekly_features(sales, counts, dates, cut, lead, length):
    recent = sales[:, cut - 84 : cut].sum(axis=1) / 12
    scale = np.maximum(5, recent)
    start = cut + lead
    stop = start + length
    phase = 2 * np.pi * dates[start].day_of_year / 365.25
    columns = [np.log1p(scale)]
    for value in (
        lead / 7,
        length / 7,
        np.sin(phase),
        np.cos(phase),
        dates[start].day_of_week / 6,
        dates[start].day / 31,
    ):
        columns.append(np.full(len(scale), value))
    for window in (7, 14, 28, 56, 84):
        span = sales[:, cut - window : cut]
        volume = counts[:, cut - window : cut].sum(axis=1)
        columns.extend(
            [
                span.sum(axis=1) / scale / window * 7,
                np.log1p(volume),
                span.max(axis=1) / scale,
                np.mean(span > 0, axis=1),
            ]
        )
    for lag in (28, 56, 364):
        if start >= lag and stop - lag <= cut:
            columns.append(
                sales[:, start - lag : stop - lag].sum(axis=1) / scale / length * 7
            )
        else:
            columns.append(np.full(len(scale), np.nan))
    return np.column_stack(columns).astype(np.float32), scale


def build_training(cash, counts, dates, cutoff):
    features, weights, targets = [], [], []
    for issue in range(84, cutoff - 6, 6):
        for lead in (0, 7, 14, 21):
            lengths = (7,) if lead < 21 else (1, 3)
            for length in lengths:
                start = issue + lead
                end = start + length
                if end > cutoff:
                    continue
                x, scale = weekly_features(cash, counts, dates, issue, lead, length)
                features.append(x)
                weights.append(scale * np.exp(-(cutoff - issue) / 270))
                targets.append(cash[:, start:end].sum(axis=1) / scale / length * 7)
    return np.concatenate(features), np.concatenate(weights), np.concatenate(targets)


def evaluate(sales_path, source, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    cash = load_sales(sales_path, products, dates)["revenue"]
    counts = invoice_counts(sales_path, products, dates)
    candidates = {}
    for month, part in rows.groupby("month"):
        period = pd.Period(month)
        begin = dates.get_loc(period.start_time)
        cutoff = begin + 7
        end = begin + period.days_in_month
        known = part.observed.to_numpy()
        np.testing.assert_allclose(cash[:, begin:cutoff].sum(axis=1), known, atol=1e-4)
        np.testing.assert_allclose(
            cash[:, begin:end].sum(axis=1), part.actual, atol=1e-4
        )
        x, w, y = build_training(cash, counts, dates, cutoff)
        params = {
            "objective": "reg:squarederror",
            "max_depth": 4,
            "eta": 0.06,
            "nthread": 4,
            "max_bin": 64,
            "seed": 42,
            "min_child_weight": 1000,
        }
        model = xgb.train(
            params, xgb.DMatrix(x, label=np.log1p(y), weight=w, nthread=4), 95
        )
        remaining = np.zeros(len(products))
        for offset in range(cutoff, end, 7):
            length = min(7, end - offset)
            features, scale = weekly_features(
                cash, counts, dates, cutoff, offset - cutoff, length
            )
            pred = model.predict(xgb.DMatrix(features, nthread=4))
            remaining += np.maximum(0, np.expm1(pred)) * scale * length / 7
        baseline = part.forecast.to_numpy() - known
        anchor = part.d4_q0_alloc.to_numpy() - known
        corrected = remaining * baseline.sum() / remaining.sum()
        for name, pred in (
            ("weeks_raw", remaining),
            ("weeks_allocated", corrected),
            ("weeks_blend", (corrected + anchor) / 2),
        ):
            candidates.setdefault(name, np.empty(len(rows)))[part.index] = known + pred
        print(month, len(x), flush=True)
    select = rows.month.le("2011-05")
    for name, prediction in candidates.items():
        rows[name] = prediction
        error = prediction - rows.actual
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
    for name in ("sales_path", "source", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
