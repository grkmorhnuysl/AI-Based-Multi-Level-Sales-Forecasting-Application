"""Test trends in products that are regularly invoiced together."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from month_start_calibration import KEYS, score
from month_start_product_mix import SELECTION_END
from scipy import sparse


def read_baskets(path, products):
    fields = ["sale_date", "invoice_no", "product_id"]
    baskets = pd.read_csv(
        path,
        usecols=fields,
        dtype={"invoice_no": str, "product_id": str},
        parse_dates=["sale_date"],
    ).drop_duplicates()
    baskets["sku"] = pd.Index(products).get_indexer(baskets.product_id)
    return baskets.loc[baskets.sku.ge(0), ["sale_date", "invoice_no", "sku"]]


def matrix(baskets, size):
    invoices = pd.MultiIndex.from_frame(
        baskets[["sale_date", "invoice_no"]]
    ).factorize()[0]
    return sparse.csr_matrix(
        (np.ones(len(baskets)), (invoices, baskets.sku)),
        shape=(len(np.unique(invoices)), size),
    )


def neighbors(known):
    weights = 1 / np.maximum(1, np.asarray(known.sum(axis=1)).ravel() - 1)
    joint = (known.T @ known).tocsr()
    adjusted = (known.T @ known.multiply(weights[:, None])).tocsr()
    support = np.asarray(known.sum(axis=0)).ravel()
    joint.setdiag(0)
    reliable = joint >= 5
    adjusted = adjusted.multiply(reliable).tocoo()
    strength = adjusted.data / np.sqrt(
        np.maximum(1, support[adjusted.row] * support[adjusted.col])
    )
    pairs = pd.DataFrame(
        {"row": adjusted.row, "peer": adjusted.col, "weight": strength}
    )
    pairs = (
        pairs.sort_values(["weight", "peer"], ascending=[False, True])
        .groupby("row")
        .head(8)
    )
    totals = pairs.groupby("row").weight.transform("sum")
    return sparse.csr_matrix(
        (pairs.weight / totals, (pairs.row, pairs.peer)), shape=joint.shape
    )


def activity(invoices, edges):
    visits = np.asarray(invoices.sum(axis=0)).ravel()
    joint = (invoices.T @ invoices).tocsr()
    paired = np.asarray(joint.multiply(edges).sum(axis=1)).ravel()
    exposure = edges @ visits
    return visits, paired, exposure


def estimate(baskets, issue, size):
    older = issue - pd.Timedelta(days=168)
    compare = issue - pd.Timedelta(days=84)
    recent = issue - pd.Timedelta(days=28)
    dates = baskets.sale_date
    edges = neighbors(matrix(baskets.loc[dates.ge(older) & dates.lt(recent)], size))
    earlier = matrix(baskets.loc[dates.ge(compare) & dates.lt(recent)], size)
    current = matrix(baskets.loc[dates.ge(recent) & dates.lt(issue)], size)
    past_visits, past_pairs, past_exposure = activity(earlier, edges)
    live_visits, live_pairs, live_exposure = activity(current, edges)
    own = np.log((live_visits + 5) / (past_visits / 2 + 5))
    peer = np.log((live_exposure + 5) / (past_exposure / 2 + 5))
    past_rate = (past_pairs + 1) / (past_exposure + 10)
    attachment = (live_pairs + 10 * past_rate) / (live_exposure + 10)
    reliable = (
        (np.diff(edges.indptr) >= 3) & (past_exposure >= 10) & (live_exposure >= 5)
    )
    weight = np.where(reliable, live_exposure / (live_exposure + 10), 0)
    return {
        "peer_growth": weight * (peer - own).clip(-0.7, 0.7),
        "attachment": weight * np.log(attachment / past_rate).clip(-0.7, 0.7),
    }, reliable


def evaluate(source, sales, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        KEYS, ignore_index=True
    )
    if rows.empty or rows.duplicated(KEYS).any():
        raise ValueError("Expected distinct product-month rows")
    products = rows["product"].unique()
    baskets = read_baskets(sales, products)
    candidates = {"reference": rows.hurdle_units.copy()}
    coverage = {}
    for month, group in rows.groupby("month"):
        np.testing.assert_array_equal(group["product"], products)
        issue = pd.Timestamp(month)
        rules, flags = estimate(baskets, issue, len(products))
        prefix, prefix_flags = estimate(
            baskets.loc[baskets.sale_date.lt(issue)], issue, len(products)
        )
        np.testing.assert_array_equal(flags, prefix_flags)
        coverage[month] = int(flags.sum())
        base = group.hurdle_units.to_numpy()
        rank = group.hurdle_units.rank(method="first", ascending=False).to_numpy()
        for name, movement in rules.items():
            np.testing.assert_allclose(movement, prefix[name], rtol=0, atol=0)
            for limit in (481, len(products)):
                for gain in (0.25, 0.5):
                    predicted = base * np.exp(
                        gain * np.where(rank <= limit, movement, 0)
                    )
                    predicted *= base.sum() / predicted.sum()
                    key = (name, limit, gain)
                    if key not in candidates:
                        candidates[key] = rows.hurdle_units.copy()
                    candidates[key].loc[group.index] = predicted
    selection = rows.loc[rows.month.le(SELECTION_END)]
    loss = (selection.actual_units - selection.hurdle_units).abs()
    options = ["reference"]
    gains = {}
    for name, forecast in candidates.items():
        early = forecast.loc[selection.index]
        saved = loss - (selection.actual_units - early).abs()
        gains[name] = saved.sum()
        stable = gains[name] > max(0, saved.groupby(selection.month).sum().max())
        if stable:
            options.append(name)
        wape, bias = score(selection.actual_units, early)
        print(f"selection {name}: WAPE {wape:.4f}, bias {bias:+.4f}, stable={stable}")
    winner = max(options, key=gains.get)
    historical = rows.loc[rows.month.gt(SELECTION_END)]
    for name in dict.fromkeys(("reference", winner)):
        wape, bias = score(
            historical.actual_units, candidates[name].loc[historical.index]
        )
        print(f"historical {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
    print(f"Eligible by month: {coverage}")
    rows["candidate_units"] = candidates[winner]
    rows[[*KEYS, "actual_units", "hurdle_units", "candidate_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
