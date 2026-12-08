"""Simulate incomplete order coverage using hindsight invoices, for diagnostics only."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from verify_day_seven_target import read_panel


def invoice_matrix(rows, products):
    invoice = rows.groupby(["invoice_no", "product_id"], sort=False).revenue.sum().reset_index()
    index = pd.Index(products).get_indexer(invoice.product_id)
    order, keys = pd.factorize(invoice.invoice_no)
    return csr_matrix((invoice.revenue, (order, index)), shape=(len(keys), len(products)))


def run(source, sales_path, trials):
    panel = read_panel(source, "forecast")
    sales = pd.read_csv(
        sales_path,
        usecols=["sale_date", "product_id", "invoice_no", "revenue"],
        dtype={"product_id": str, "invoice_no": str}, parse_dates=["sale_date"],
    )
    sales = sales.loc[sales.product_id.isin(panel["product"])]
    periods = []
    for month, rows in panel.groupby("month", sort=True):
        start = pd.Timestamp(month)
        cutoff = start + pd.Timedelta(days=7)
        end = start + pd.offsets.MonthBegin()
        later = sales.loc[sales.sale_date.between(cutoff, end, inclusive="left")]
        earlier = sales.loc[sales.sale_date.between(cutoff - pd.Timedelta(days=84), cutoff, inclusive="left")]
        actual_orders = invoice_matrix(later, rows["product"])
        past_orders = invoice_matrix(earlier, rows["product"])
        base = (rows.forecast - rows.observed).to_numpy()
        actual = (rows.actual - rows.observed).to_numpy()
        np.testing.assert_allclose(np.asarray(actual_orders.sum(axis=0)).ravel(), actual, atol=1e-4)
        order_rank = pd.Series(base).rank(method="first", ascending=False).to_numpy()
        periods.append((actual_orders, past_orders, base, actual, order_rank, (end - cutoff).days))
    total = panel.actual.sum()
    target = 27.367343174718854
    rng = np.random.default_rng(17)
    print("HINDSIGHT ONLY: these invoices were not known at the forecast cutoff")
    print("top_skus coverage false_value mean_wape p10_wape p90_wape passes")
    for coverage in (0.25, 0.5, 0.75, 0.9):
        for noise in (0, 0.15):
            scores = {count: (np.zeros(trials), np.zeros(trials)) for count in (100, 481)}
            for orders, old, base, actual, rank, horizon in periods:
                for i in range(trials):
                    visible = rng.random(orders.shape[0]) < coverage
                    booked = np.asarray(orders.T @ visible.astype(float)).ravel()
                    if noise:
                        wrong = rng.random(old.shape[0]) < coverage * noise * horizon / 84
                        booked += np.asarray(old.T @ wrong.astype(float)).ravel()
                    corrected = booked / (coverage * (1 + noise))
                    for count, (error, bias) in scores.items():
                        forecast = np.where(rank <= count, (base + corrected) / 2, base)
                        error[i] += np.abs(forecast - actual).sum()
                        bias[i] += (forecast - actual).sum()
            for count, (error, bias) in scores.items():
                wape, signed = error * 100 / total, bias * 100 / total
                passed = (wape <= target) & (np.abs(signed) <= 5)
                lo, hi = np.quantile(wape, [0.1, 0.9])
                print(count, coverage, noise, round(wape.mean(), 4), round(lo, 4), round(hi, 4),
                      f"{passed.sum()}/{trials}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("sales_path", type=Path)
    parser.add_argument("--trials", type=int, default=120)
    run(**vars(parser.parse_args()))
