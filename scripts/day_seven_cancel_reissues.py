"""Use unresolved cancellations as a possible signal of future replacement invoices."""

import argparse
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from app.retail_workbook import column_indices, identifier
from openpyxl import load_workbook

KEYS = ["customer_id", "product_id", "quantity", "price_key"]
MAX_DELAY = 28


def read_cancellations(archive, products):
    rows = []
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
                invoice = identifier(row[columns["invoice_no"]])
                if not invoice.upper().startswith("C"):
                    continue
                customer = identifier(row[columns["customer_id"]])
                product = identifier(row[columns["product_id"]])
                date = row[columns["sale_date"]]
                quantity = row[columns["quantity"]]
                price = row[columns["unit_price"]]
                if (
                    customer
                    and product in products
                    and date
                    and quantity
                    and quantity < 0
                    and price
                    and price > 0
                ):
                    rows.append(
                        (
                            customer,
                            product,
                            -quantity,
                            round(price * 10_000),
                            date.date(),
                            -quantity * price,
                        )
                    )
    finally:
        workbook.close()
    result = pd.DataFrame(rows, columns=[*KEYS, "date", "value"])
    result["date"] = pd.to_datetime(result.date)
    return result


def match_delays(cancel_dates, valid_invoices):
    replacements = np.full(len(cancel_dates), MAX_DELAY + 1, dtype=int)
    next_available = 0
    for index, date in enumerate(cancel_dates):
        item = max(next_available, np.searchsorted(valid_invoices, date, side="right"))
        if item < len(valid_invoices) and valid_invoices[item] - date <= MAX_DELAY:
            replacements[index] = valid_invoices[item] - date
            next_available = item + 1
    return replacements


def link(cancellations, sales_path):
    sale = pd.read_csv(
        sales_path,
        usecols=[*KEYS[:-1], "sale_date", "unit_price"],
        dtype={"customer_id": str, "product_id": str},
        parse_dates=["sale_date"],
    ).dropna(subset=["customer_id"])
    sale["price_key"] = np.rint(10_000 * sale.unit_price).astype(int)
    sale = sale.merge(
        cancellations[KEYS].drop_duplicates(), on=KEYS, validate="many_to_one"
    )
    sale["day"] = sale.sale_date.to_numpy().astype("datetime64[D]").astype(int)
    positives = {
        key: np.sort(group.day.to_numpy()) for key, group in sale.groupby(KEYS)
    }
    cancellations = cancellations.sort_values("date", ignore_index=True)
    cancellations["day"] = (
        cancellations.date.to_numpy().astype("datetime64[D]").astype(int)
    )
    delays = np.full(len(cancellations), MAX_DELAY + 1, dtype=int)
    for key, group in cancellations.groupby(KEYS):
        delays[group.index] = match_delays(
            group.day.to_numpy(), positives.get(key, np.empty(0, dtype=int))
        )
    return cancellations.assign(delay=delays)


def features(cancellations, products, cutoff, horizon):
    cut = cutoff.to_datetime64().astype("datetime64[D]").astype(int)
    history = cancellations[cancellations.day + MAX_DELAY < cut].delay.to_numpy()
    known = cancellations[cancellations.day.between(cut - MAX_DELAY, cut - 1)].copy()
    known["age"] = cut - known.day
    # A match on the cutoff date or later is invisible to the forecast.
    pending = known[known.delay.ge(known.age)].copy()
    rate = {}
    for age in range(1, MAX_DELAY + 1):
        at_risk = (history >= age).sum()
        match = (
            (history >= age) & (history <= min(MAX_DELAY, age + horizon - 1))
        ).sum()
        rate[age] = (match + 1) / (at_risk + 20)
    pending["estimated"] = pending.value * pending.age.map(rate)
    recent = pending[pending.age.le(7)]
    columns = []
    for window in (recent, pending):
        groups = window.groupby("product_id")
        stats = groups.agg(
            amount=("value", "sum"),
            count=("value", "size"),
            expected=("estimated", "sum"),
        )
        columns.append(np.log1p(stats.reindex(products, fill_value=0).to_numpy()))
    return np.column_stack(columns)


def evaluate(archive, sales_path, reference, output):
    panel = pd.read_csv(reference, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = panel["product"].unique()
    transactions = link(read_cancellations(archive, set(products)), sales_path)
    print("Observed eligible cancellations:", len(transactions))
    data = np.empty((len(panel), 6))
    for month_id, rows in panel.groupby("month"):
        month = pd.Period(month_id, freq="M")
        data[rows.index] = features(
            transactions,
            products,
            month.start_time + pd.Timedelta(days=7),
            month.days_in_month - 7,
        )
    for index, values in enumerate(data.T):
        panel[f"cancel_reissue_{index}"] = values
    panel.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "sales_path", "reference", "output"):
        parser.add_argument(name, type=Path)
    evaluate(**vars(parser.parse_args()))
