"""Use contemporaneous demand from products with similar catalog descriptions."""

import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from product_month_start_revenue import build_month, load_sales
from scipy.sparse import csr_matrix


def peer_graph(catalog, products, cutoff):
    known = catalog.loc[catalog.sale_date.lt(cutoff)].drop_duplicates(
        "product_id", keep="last"
    )
    texts = known.set_index("product_id").description.reindex(products).fillna("")
    tokens = [
        set(re.findall(r"[A-Z]{3,}", description.upper())) for description in texts
    ]
    dictionary = {}
    item_ids, token_ids = [], []
    for row, words in enumerate(tokens):
        for word in sorted(words):
            token_ids.append(dictionary.setdefault(word, len(dictionary)))
            item_ids.append(row)
    matrix = csr_matrix(
        (np.ones(len(item_ids)), (item_ids, token_ids)),
        shape=(len(products), len(dictionary)),
    )
    frequency = np.asarray(matrix.sum(axis=0)).ravel()
    matrix = matrix.multiply(np.log((1 + len(products)) / (1 + frequency))).tocsr()
    norm = np.sqrt(np.asarray(matrix.multiply(matrix).sum(axis=1)).ravel())
    matrix = matrix.multiply(1 / np.maximum(norm[:, None], 1e-9)).tocsr()
    similarity = (matrix @ matrix.T).toarray()
    np.fill_diagonal(similarity, 0)
    top = np.argpartition(similarity, -12, axis=1)[:, -12:]
    weights = np.take_along_axis(similarity, top, axis=1) ** 3
    weights /= np.maximum(weights.sum(axis=1, keepdims=True), 1e-9)
    return top, weights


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
        dtype={"product_id": str},
    )
    catalog = catalog[catalog.product_id.isin(products)].sort_values(
        "sale_date", kind="stable"
    )
    cash = sales["revenue"]
    history = []
    predictions = {}
    for month in pd.period_range("2010-02", rows.month.max(), freq="M"):
        issue = dates.get_loc(month.start_time)
        cut = issue + 7
        features, scale, observed, target = build_month(sales, dates, issue, 7)
        top, weights = peer_graph(catalog, products, str(dates[cut].date()))
        peer_signal = []
        for left, right in (
            (issue, cut),
            (issue - 7, issue),
            (cut - 28, cut),
            (cut - 56, cut),
            (cut - 84, cut),
        ):
            amount = cash[:, max(0, left) : right].sum(axis=1)
            peer_signal.append((weights * (amount / scale)[top]).sum(axis=1))
        features = np.column_stack([features, *peer_signal])
        current = rows.month.eq(str(month))
        if current.any():
            fit_x, fit_weight, label = [
                np.concatenate(values) for values in zip(*history, strict=True)
            ]
            np.testing.assert_allclose(
                observed + target, rows.loc[current, "actual"], atol=1e-4
            )
            initial = rows.loc[current, "forecast"].to_numpy() - observed
            anchor = rows.loc[current, "d4_q0_alloc"].to_numpy() - observed
            for depth in (2, 4, 6):
                model = xgb.train(
                    {
                        "objective": "reg:squarederror",
                        "max_depth": depth,
                        "eta": 0.05,
                        "min_child_weight": 300,
                        "nthread": 3,
                        "seed": 42,
                    },
                    xgb.DMatrix(
                        fit_x, label=np.log1p(label), weight=fit_weight, nthread=3
                    ),
                    105,
                )
                raw = (
                    np.maximum(
                        0, np.expm1(model.predict(xgb.DMatrix(features, nthread=3)))
                    )
                    * scale
                )
                normalized = raw * initial.sum() / raw.sum()
                for tag, remaining in (
                    ("raw", raw),
                    ("allocated", normalized),
                    ("blend", (normalized + anchor) / 2),
                ):
                    name = f"depth{depth}_{tag}"
                    predictions.setdefault(name, np.empty(len(rows)))[current] = (
                        observed + remaining
                    )
            print(month, flush=True)
        history.append((features, scale, target / scale))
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
