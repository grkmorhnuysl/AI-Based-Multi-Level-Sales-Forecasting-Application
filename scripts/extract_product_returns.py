"""Extract dated cancellations and returns from the original Online Retail workbook."""

import argparse
from collections import defaultdict
from pathlib import Path

import openpyxl
import pandas as pd
from app.retail_workbook import column_indices, identifier


def extract(workbook_path, output):
    result = defaultdict(lambda: [0, 0.0, 0.0])
    workbook = openpyxl.load_workbook(workbook_path, read_only=True, data_only=True)
    try:
        for sheet in workbook:
            rows = sheet.values
            columns = column_indices(next(rows))
            for row in rows:
                invoice = identifier(row[columns["invoice_no"]])
                quantity = row[columns["quantity"]]
                price = row[columns["unit_price"]]
                if quantity is None or price is None:
                    continue
                if not invoice.upper().startswith("C") and quantity >= 0:
                    continue
                day = row[columns["sale_date"]]
                product = identifier(row[columns["product_id"]])
                if day is None or not product:
                    continue
                values = result[day.date().isoformat(), product]
                values[0] += 1
                values[1] += abs(quantity)
                values[2] += abs(quantity * price)
    finally:
        workbook.close()
    frame = pd.DataFrame(
        [(*key, *value) for key, value in result.items()],
        columns=[
            "sale_date",
            "product_id",
            "return_lines",
            "return_units",
            "return_value",
        ],
    )
    frame.to_csv(output, index=False, mode="x")
    print("Product-days", len(frame))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook_path", type=Path)
    parser.add_argument("output", type=Path)
    extract(**vars(parser.parse_args()))
