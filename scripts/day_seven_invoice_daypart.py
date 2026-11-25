"""Recover time-of-day features using only canonical positive invoice lines."""

import argparse
from datetime import datetime
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from openpyxl import load_workbook


def matched_lines(path, sales):
    if sales.duplicated(["source_sheet", "source_row"]).any():
        raise ValueError("Duplicate canonical row reference")
    count = 0
    with ZipFile(path) as archive:
        workbook = load_workbook(
            BytesIO(archive.read("online_retail_II.xlsx")),
            read_only=True,
            data_only=True,
        )
    try:
        for sheet in workbook.worksheets:
            expected = {
                row.source_row: row
                for row in sales[sales.source_sheet.eq(sheet.title)].itertuples(
                    index=False
                )
            }
            rows = sheet.values
            headers = next(rows)
            timestamp = headers.index("InvoiceDate")
            item = headers.index("StockCode")
            invoice = headers.index("Invoice")
            for number, cells in enumerate(rows, start=2):
                row = expected.get(number)
                if row is None:
                    continue
                time = cells[timestamp]
                if (
                    not isinstance(time, datetime)
                    or time.date().isoformat() != row.sale_date
                    or str(cells[item]).strip() != row.product_id
                    or str(cells[invoice]).strip() != row.invoice_no
                ):
                    raise ValueError(
                        f"Raw and canonical keys differ at {sheet.title}:{number}"
                    )
                count += 1
                yield row, time
    finally:
        workbook.close()
    if count != len(sales):
        raise ValueError(f"Matched {count} of {len(sales)} canonical lines")
    print("Matched canonical lines:", count)


def aggregate(path, canonical, products, dates):
    keys = [
        "sale_date",
        "product_id",
        "invoice_no",
        "revenue",
        "source_sheet",
        "source_row",
    ]
    sales = pd.read_csv(
        canonical, usecols=keys, dtype={"product_id": str, "invoice_no": str}
    )
    sales = sales[sales.product_id.isin(products) & sales.sale_date.isin(dates)]
    product_index = {product: index for index, product in enumerate(products)}
    date_index = {day: index for index, day in enumerate(dates)}
    amount = np.zeros((len(products), len(dates), 4))
    for row, time in matched_lines(path, sales):
        band = sum(time.hour >= breakpoint for breakpoint in (11, 13, 15))
        amount[product_index[row.product_id], date_index[row.sale_date], band] += (
            row.revenue
        )
    return amount


def features(amount, start):
    windows = (
        amount[:, start : start + 7],
        amount[:, start - 28 : start],
        amount[:, start - 84 : start],
    )
    result = []
    for values in windows:
        total = values.sum(axis=1)
        denominator = total.sum(axis=1, keepdims=True)
        result.append(
            np.divide(
                total, denominator, out=np.zeros_like(total), where=denominator > 0
            )
        )
    return np.column_stack(result)


def evaluate(archive, canonical, source, output):
    panel = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = panel["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(panel.month.max()).end_time.normalize()
    )
    amount = aggregate(archive, canonical, products, dates.strftime("%Y-%m-%d"))
    data = np.empty((len(panel), 12))
    for month, group in panel.groupby("month"):
        start = dates.get_loc(pd.Timestamp(month + "-01"))
        end = start + dates[start].days_in_month
        np.testing.assert_allclose(
            amount[:, start : start + 7].sum(axis=(1, 2)), group.observed, atol=1e-4
        )
        np.testing.assert_allclose(
            amount[:, start:end].sum(axis=(1, 2)), group.actual, atol=1e-4
        )
        data[group.index] = features(amount, start)
    for index in range(data.shape[1]):
        panel[f"daypart_{index}"] = data[:, index]
    panel.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "canonical", "source", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
