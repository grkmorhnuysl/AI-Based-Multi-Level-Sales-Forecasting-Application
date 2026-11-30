"""Match worksheet copies by raw invoice and line identity, preserving multiplicity."""

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from openpyxl import load_workbook

FIRST_DAY = "2010-12-01"
LAST_DAY = "2010-12-09"
HEADERS = (
    "Invoice",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "Price",
    "Customer ID",
    "Country",
)


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def identifier(value):
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return "" if value is None else str(value).strip()


def line_identity(cells):
    invoice, sku, description, quantity, stamp, price, customer, country = cells
    return (
        identifier(invoice),
        stamp.isoformat(),
        identifier(customer),
        identifier(country),
        identifier(sku),
        int(quantity),
        Decimal(str(price)),
        description,
    )


def scan(workbook_path, canonical_path):
    physical = defaultdict(dict)
    with canonical_path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if FIRST_DAY <= row["sale_date"] <= LAST_DAY:
                sheet, number = row["source_sheet"], int(row["source_row"])
                if number in physical[sheet]:
                    raise ValueError("Canonical physical key is repeated")
                physical[sheet][number] = (
                    row["invoice_no"],
                    row["sale_date"],
                    row["customer_id"],
                    row["country"],
                    row["product_id"],
                    int(row["quantity"]),
                    Decimal(row["unit_price"]),
                )
    raw, positive, ordered = {}, {}, {}
    workbook = load_workbook(workbook_path, read_only=True, data_only=True)
    try:
        for sheet in workbook.worksheets:
            expected = physical[sheet.title]
            rows = sheet.values
            if next(rows) != HEADERS:
                raise ValueError("Unexpected raw worksheet schema")
            raw[sheet.title], positive[sheet.title], ordered[sheet.title] = (
                Counter(),
                Counter(),
                [],
            )
            seen = set()
            for number, cells in enumerate(rows, 2):
                stamp = cells[4]
                if (
                    not isinstance(stamp, datetime)
                    or not FIRST_DAY <= stamp.date().isoformat() <= LAST_DAY
                ):
                    continue
                key = line_identity(cells)
                raw[sheet.title][key] += 1
                ordered[sheet.title].append(key)
                invoice, _, customer, country, sku, quantity, price, _ = key
                included = (
                    not invoice.upper().startswith("C") and quantity > 0 and price > 0
                )
                if included:
                    canonical = (
                        invoice,
                        stamp.date().isoformat(),
                        customer,
                        country,
                        sku,
                        quantity,
                        price,
                    )
                    if canonical != expected.get(number):
                        raise ValueError(
                            f"Raw and canonical line differ at {sheet.title}:{number}"
                        )
                    seen.add(number)
                    positive[sheet.title][key] += 1
                elif number in expected:
                    raise ValueError("Excluded raw line was found in canonical data")
            if seen != expected.keys():
                raise ValueError(
                    f"Canonical source references are missing from {sheet.title}"
                )
    finally:
        workbook.close()
    left, right = raw
    return raw, positive, ordered[left] == ordered[right]


def summarize(raw, positive, same_order):
    left, right = raw
    repeated = positive[left] & positive[right]
    batches = defaultdict(Counter)
    for name, lines in raw.items():
        for key, count in lines.items():
            batches[name][key[:4]] += count
    shared_invoices = set(batches[left]) & set(batches[right])
    reduction = sum(count * key[5] * key[6] for key, count in repeated.items())
    return {
        "window": [FIRST_DAY, LAST_DAY],
        "raw_rows": {name: sum(counts.values()) for name, counts in raw.items()},
        "raw_unmatched_rows": {
            left: (raw[left] - raw[right]).total(),
            right: (raw[right] - raw[left]).total(),
        },
        "raw_rows_same_sequence": same_order,
        "raw_invoice_time_customer_country_groups": {
            name: len(groups) for name, groups in batches.items()
        },
        "raw_shared_invoice_event_groups": len(shared_invoices),
        "positive_rows": {name: counts.total() for name, counts in positive.items()},
        "positive_cross_sheet_pairs": repeated.total(),
        "positive_duplicated_content_keys_within_one_sheet": sum(
            count > 1 for count in repeated.values()
        ),
        "positive_legitimate_extra_multiplicity_preserved": sum(
            count - 1 for count in repeated.values()
        ),
        "one_copy_positive_revenue_gbp": str(reduction.quantize(Decimal("0.0001"))),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("workbook", "canonical", "output"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    report = {
        "workbook_sha256": digest(args.workbook),
        "canonical_sha256": digest(args.canonical),
        **summarize(*scan(args.workbook, args.canonical)),
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
