"""Backtest product-group forecasts built from catalog words and customer overlap."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from month_start_calibration import KEYS, score
from month_start_pooled_mix import load_series, predict_models
from month_start_product_mix import SELECTION_END
from scipy import sparse
from scipy.cluster.vq import kmeans2
from scipy.sparse.linalg import svds

GROUP_CUTOFF = "2010-12-01"


def build_links(path, products):
    sales = pd.read_csv(
        path,
        usecols=["sale_date", "product_id", "customer_id", "description"],
        dtype={"product_id": str, "customer_id": str},
    )
    known = sales.loc[sales.sale_date.lt(GROUP_CUTOFF) & sales.product_id.isin(products)]
    baskets = known[["product_id", "customer_id"]].dropna().drop_duplicates()
    descriptions = (
        known.dropna(subset=["description"])
        .sort_values("sale_date")
        .drop_duplicates("product_id", keep="last")
        .set_index("product_id")
        .description
    )
    tokens = descriptions.str.upper().str.findall(r"[A-Z]{3,}").explode().dropna()
    catalog = tokens.rename("token").reset_index().drop_duplicates()
    return {"customer": baskets, "catalog": catalog}


def product_embedding(links, products):
    other = links.columns[1]
    columns = pd.Categorical(links[other]).codes
    rows = pd.Index(products).get_indexer(links.product_id)
    matrix = sparse.csr_matrix(
        (np.ones(len(rows)), (rows, columns)), shape=(len(products), int(columns.max()) + 1)
    )
    frequency = np.asarray(matrix.sum(axis=0)).ravel()
    useful = (frequency >= 2) & (frequency <= 0.3 * len(products))
    matrix = matrix[:, useful].multiply(np.log1p(len(products) / frequency[useful])).tocsr()
    length = np.sqrt(np.asarray(matrix.power(2).sum(axis=1)).ravel()).clip(1e-8)
    matrix = matrix.multiply(1 / length[:, None]).tocsr()
    left, singular, _ = svds(matrix, k=24, random_state=42)
    return left * np.sqrt(singular), np.diff(matrix.indptr) > 0


def product_groups(embedding, known, count):
    fitted, labels = kmeans2(embedding[known], count, minit="++", iter=35, seed=42)
    if not np.isfinite(fitted).all():
        raise ValueError("Group fit returned nonfinite centers")
    full = np.empty(len(embedding), dtype=int)
    full[known] = labels
    full[~known] = count
    return pd.factorize(full, sort=True)[0]


def group_arrays(arrays, labels):
    count = labels.max() + 1
    aggregated = []
    for source in arrays[:-1]:
        target = np.zeros((count, source.shape[1]))
        np.add.at(target, labels, source)
        aggregated.append(target)
    selling_days = np.diff(aggregated[0], axis=1) > 0
    aggregated.append(np.pad(np.cumsum(selling_days, axis=1), ((0, 0), (1, 0))))
    return aggregated


def seasonal_estimate(rows, dates, revenue):
    projected = []
    for month, group in rows.groupby("month", sort=True):
        issue = pd.Timestamp(month)
        day = dates.get_loc(issue)
        history = dates.get_loc(issue - pd.DateOffset(months=3))
        previous = issue - pd.DateOffset(years=1)
        start = dates.get_loc(previous)
        end = dates.get_loc(previous + pd.offsets.MonthBegin(1))
        last_year = revenue[:, end] - revenue[:, start]
        recent = revenue[:, day] - revenue[:, history]
        estimate = 0.5 * last_year / max(1, last_year.sum())
        estimate += 0.5 * recent / max(1, recent.sum())
        projected.append(pd.Series(estimate, index=group.index))
    return pd.concat(projected)


def group_predictions(rows, dates, arrays, labels):
    columns = ["month", "group", "actual_units", "calibrated_units"]
    represented = rows.copy()
    represented["group"] = np.tile(labels, rows.month.nunique())
    represented["calibrated_units"] = represented.candidate_units
    aggregates = represented[columns].groupby(["month", "group"], as_index=False).sum()
    matrices = group_arrays(arrays, labels)
    forecasts = predict_models(aggregates, dates, matrices, enriched=False)
    forecasts["seasonal"] = seasonal_estimate(forecasts, dates, matrices[0])
    predictions = {}
    for name in ("seasonal", "absolute", "squared", "log"):
        money = forecasts[name].clip(lower=0)
        total = money.groupby(forecasts.month).transform("sum").clip(lower=1e-12)
        budget = forecasts.calibrated_units.groupby(forecasts.month).transform("sum")
        info = forecasts[["month", "group", "calibrated_units"]].assign(
            target=money * budget / total
        )
        match = represented[["month", "group"]].merge(
            info, on=["month", "group"], validate="many_to_one"
        )
        scale = (match.target / match.calibrated_units.replace(0, np.nan)).fillna(1)
        alternative = rows.candidate_units * scale.to_numpy()
        adjusted_total = alternative.groupby(rows.month).transform("sum")
        if adjusted_total.le(0).any():
            raise ValueError("Missing group predictions")
        alternative *= rows.candidate_units.groupby(rows.month).transform("sum") / adjusted_total
        for weight in (0.25, 0.5):
            predictions[name, weight] = (1 - weight) * rows.candidate_units + weight * alternative
    return predictions


def evaluate(source, sales, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    products = rows["product"].unique()
    if (
        rows.empty
        or rows.duplicated(KEYS).any()
        or not rows.groupby("month").size().eq(len(products)).all()
    ):
        raise ValueError("Expected the same cohort every month")
    dates, arrays = load_series(sales, products, enriched=False)
    selection = rows.month.le(SELECTION_END)
    early = rows.loc[selection]
    baseline = (early.candidate_units - early.actual_units).abs()
    best = rows.candidate_units.copy()
    best_name = None
    best_gain = 0
    for kind, links in build_links(sales, products).items():
        embedding, known = product_embedding(links, products)
        for count in (24, 48):
            labels = product_groups(embedding, known, count)
            pool = group_predictions(rows, dates, arrays, labels)
            for (method, weight), prediction in pool.items():
                gain = baseline - (prediction.loc[selection] - early.actual_units).abs()
                by_month = gain.groupby(early.month).sum()
                enough = by_month.sum() > max(0, by_month.max())
                name = (kind, count, method, weight)
                print(f"selection {name}: GBP gained {gain.sum() / 10_000:.2f}; robust {enough}")
                if enough and gain.sum() > best_gain:
                    best_gain, best_name, best = gain.sum(), name, prediction
    print(f"Selected on earlier months: {best_name}")
    test = rows.loc[~selection]
    for name, prediction in (
        ("reference", test.candidate_units),
        ("selected", best.loc[~selection]),
    ):
        wape, bias = score(test.actual_units, prediction)
        print(f"historical {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
    rows["group_units"] = best
    rows[[*KEYS, "actual_units", "candidate_units", "group_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
