"""Test unpriced workbook adjustments as signals without changing sales outcomes."""

import argparse
import re
from collections import defaultdict
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from app.retail_workbook import column_indices, identifier
from openpyxl import load_workbook
from product_month_start_revenue import load_sales

MEASURES = ("positive", "negative", "flagged_loss", "other_lines")
LOSS = re.compile(r"damag|broken|missing|theft|lost|crush|rust|wet", re.IGNORECASE)


def extract(archive, products, date_labels):
    index = {product: item for item, product in enumerate(products)}
    time = {date: day for day, date in enumerate(date_labels)}
    result = np.zeros((len(products), len(date_labels), len(MEASURES)))
    counts = defaultdict(int)
    with ZipFile(archive) as bundle:
        workbook = load_workbook(
            BytesIO(bundle.read("online_retail_II.xlsx")),
            read_only=True,
            data_only=True,
        )
    try:
        for sheet in workbook:
            records = sheet.values
            columns = column_indices(next(records))
            for row in records:
                quantity = row[columns["quantity"]]
                if row[columns["unit_price"]] != 0 or not quantity:
                    continue
                invoice = identifier(row[columns["invoice_no"]])
                if not invoice or invoice.upper().startswith("C"):
                    continue
                product = identifier(row[columns["product_id"]])
                timestamp = row[columns["sale_date"]]
                if (
                    product not in index
                    or timestamp is None
                    or timestamp.strftime("%Y-%m-%d") not in time
                ):
                    continue
                note = str(row[columns["description"]] or "")
                loss = quantity < 0 and bool(LOSS.search(note))
                result[index[product], time[timestamp.strftime("%Y-%m-%d")]] += (
                    max(0, quantity),
                    max(0, -quantity),
                    -quantity if loss else 0,
                    0 if loss else 1,
                )
                counts["flagged_loss" if loss else "other"] += 1
    finally:
        workbook.close()
    print("Observed zero-price workbook records:", dict(counts))
    return result


def features(values, cut):
    totals = [
        np.log1p(values[:, cut - length : cut].sum(axis=1))
        for length in (7, 28, 84, 168)
    ]
    return np.column_stack(totals)


def recovery_features(values, units, cut):
    start = cut - 168
    day = np.arange(start, cut)
    products = np.arange(len(units))
    known = np.column_stack([np.zeros(len(units)), np.cumsum(units[:, :cut], axis=1)])
    columns = []
    for index in range(3):
        event = np.where(values[:, start:cut, index] > 0, day, -1).max(axis=1)
        present = event >= 0
        event = np.maximum(start, event)
        elapsed = cut - event - 1
        before = (known[products, event] - known[products, event - 28]) / 28
        first = known[products, np.minimum(event + 8, cut)] - known[products, event + 1]
        recovery = known[:, cut] - known[products, event + 1]
        magnitude = values[products, event, index]
        columns.extend(
            [
                np.where(present, np.log1p(elapsed), np.log1p(168)),
                np.where(present, np.log1p(magnitude / (5 + 7 * before)), 0),
                np.where(
                    present, np.log1p(first / (5 + np.minimum(elapsed, 7) * before)), 0
                ),
                np.where(present, np.log1p(recovery / (5 + elapsed * before)), 0),
            ]
        )
    return np.column_stack(columns)


def evaluate(archive, reference, output, sales_path=None):
    panel = pd.read_csv(reference, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = panel["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(panel.month.max()).end_time.normalize()
    )
    values = extract(archive, products, dates.strftime("%Y-%m-%d"))
    data = np.empty((len(panel), 16))
    if sales_path:
        sales = load_sales(sales_path, products, dates)
        recovery = np.empty((len(panel), 12))
    for month, rows in panel.groupby("month"):
        start = dates.get_loc(pd.Timestamp(f"{month}-01"))
        data[rows.index] = features(values, start + 7)
        if sales_path:
            np.testing.assert_allclose(
                sales["revenue"][:, start : start + 7].sum(axis=1),
                rows.observed,
                atol=1e-4,
            )
            recovery[rows.index] = recovery_features(
                values, sales["quantity"], start + 7
            )
    for index, values_for_column in enumerate(data.T):
        panel[f"stock_move_{index}"] = values_for_column
    if sales_path:
        for index, column in enumerate(recovery.T):
            panel[f"stock_recovery_{index}"] = column
    panel.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "reference", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument(
        "--sales-path",
        type=Path,
        help="Include subsequent sales observed before the cutoff",
    )
    evaluate(**vars(parser.parse_args()))
