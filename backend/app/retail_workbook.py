"""Profile an Online Retail II workbook and produce a canonical CSV."""

import argparse
import csv
import hashlib
import json
from collections import Counter
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from tempfile import TemporaryDirectory

from app.canonical_csv import COLUMNS, money_units

ALIASES = {
    "invoice_no": ("Invoice", "InvoiceNo"),
    "product_id": ("StockCode",),
    "customer_id": ("Customer ID", "CustomerID"),
    "country": ("Country",),
    "quantity": ("Quantity",),
    "unit_price": ("Price", "UnitPrice"),
    "sale_date": ("InvoiceDate",),
    "description": ("Description",),
}


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def column_indices(headers):
    indices = {}
    for field, aliases in ALIASES.items():
        matches = [index for index, header in enumerate(headers) if header in aliases]
        if len(matches) != 1:
            raise ValueError(f"Expected one column for {field}, found {len(matches)}")
        indices[field] = matches[0]
    return indices


def clean(value):
    return "" if value is None else str(value).strip()


def identifier(value):
    if isinstance(value, float):
        if not value.is_integer() or abs(value) >= 10**15:
            raise ValueError(f"Invalid numeric identifier: {value!r}")
        return str(int(value))
    return clean(value)


def decimal_value(value):
    try:
        result = Decimal(str(value))
    except InvalidOperation as error:
        raise ValueError(f"Invalid number: {value!r}") from error
    if not result.is_finite():
        raise ValueError(f"Non-finite number: {value!r}")
    return result


def canonical_row(record, sheet, row_number):
    sale_date = record["sale_date"]
    if not isinstance(sale_date, date):
        raise ValueError("Invalid InvoiceDate")
    if isinstance(sale_date, datetime):
        sale_date = sale_date.date()
    product_id = identifier(record["product_id"])
    invoice_no = identifier(record["invoice_no"])
    if not product_id or not invoice_no:
        raise ValueError("Missing StockCode or invoice identifier")

    quantity = decimal_value(record["quantity"])
    price = decimal_value(record["unit_price"])
    if invoice_no.lower().startswith("c"):
        return None, "cancelled_invoice"
    if quantity <= 0:
        return None, "nonpositive_quantity"
    if price <= 0:
        return None, "nonpositive_price"
    if quantity != int(quantity):
        raise ValueError("Quantity must be integral")

    price_text = format(price, "f")
    whole, _, fraction = price_text.partition(".")
    if len(fraction.rstrip("0")) > 4:
        raise ValueError(f"Unit price exceeds four decimal places: {price_text}")
    price_text = f"{whole}.{fraction[:4].ljust(4, '0')}"
    revenue_units = int(quantity) * money_units(price_text)
    revenue_text = f"{revenue_units // 10000}.{revenue_units % 10000:04d}"
    money_units(revenue_text)

    return (
        (
            sale_date.isoformat(),
            invoice_no,
            product_id,
            identifier(record["customer_id"]),
            clean(record["country"]),
            int(quantity),
            price_text,
            revenue_text,
            sheet,
            row_number,
            clean(record["description"]),
        ),
        None,
    )


def prepare(workbook_path, output, *, verify_uci_coverage=False):
    from openpyxl import load_workbook

    profile = {
        "adapter_version": "uci502-sheet-overlap-v2",
        "policy_version": "positive-sales-gbp-v1",
        "raw_sha256": sha256(workbook_path),
        "sheets": {},
        "canonical_rows": 0,
    }
    exclusions = Counter()
    overlap = Counter()
    excluded_rows = []
    output.parent.mkdir(parents=True, exist_ok=True)
    workbook = load_workbook(workbook_path, read_only=True, data_only=True)
    try:
        with TemporaryDirectory(dir=output.parent) as temporary:
            staged = Path(temporary) / output.name
            with staged.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream, lineterminator="\n")
                writer.writerow(COLUMNS)
                for sheet in workbook.worksheets:
                    rows = sheet.values
                    headers = tuple(map(clean, next(rows, ())))
                    indices = column_indices(headers)
                    missing = Counter(dict.fromkeys(indices, 0))
                    dates = Counter()
                    count = 0
                    for row_number, cells in enumerate(rows, start=2):
                        count += 1
                        record = {field: cells[index] for field, index in indices.items()}
                        missing.update(field for field, value in record.items() if not clean(value))
                        try:
                            row, reason = canonical_row(record, sheet.title, row_number)
                        except ValueError as error:
                            raise ValueError(f"{sheet.title}:{row_number}: {error}") from error
                        source_date = record["sale_date"]
                        dates[source_date.strftime("%Y-%m-%d")] += 1
                        # UCI 502 repeats nine days across its annual worksheets.
                        # Consume one matching occurrence at a time, never a whole invoice.
                        if row and "2010-12-01" <= row[0] <= "2010-12-09":
                            key = row[:8] + row[10:]
                            if sheet == workbook.worksheets[0]:
                                overlap[key] += 1
                            elif sheet == workbook.worksheets[1] and overlap[key]:
                                overlap[key] -= 1
                                reason = "cross_sheet_overlap"
                        if reason is not None:
                            exclusions[reason] += 1
                            excluded_rows.append(
                                {
                                    "source_sheet": sheet.title,
                                    "source_row": row_number,
                                    "reason": reason,
                                }
                            )
                        else:
                            writer.writerow(row)
                            profile["canonical_rows"] += 1
                    profile["sheets"][sheet.title] = {
                        "columns": headers,
                        "rows": count,
                        "min_date": min(dates, default=None),
                        "max_date": max(dates, default=None),
                        "row_count_by_month": dict(sorted(_monthly_counts(dates).items())),
                        "missing": dict(missing),
                    }
            profile["raw_rows"] = sum(sheet["rows"] for sheet in profile["sheets"].values())
            profile["exclusions"] = dict(sorted(exclusions.items()))
            profile["excluded_rows"] = excluded_rows
            if profile["raw_rows"] != profile["canonical_rows"] + exclusions.total():
                raise ValueError("Raw row count does not equal canonical rows plus exclusions")
            if verify_uci_coverage:
                profile.update(uci_coverage(profile))
            profile["canonical_sha256"] = sha256(staged)
            staged.replace(output)
    finally:
        workbook.close()
    return profile


def _monthly_counts(dates):
    months = Counter()
    for day, count in dates.items():
        months[day[:7]] += count
    return months


def uci_coverage(profile):
    """Check the workbook against the date window published by UCI dataset 502."""
    complete = ["2009-12"]
    complete.extend(f"2010-{month:02d}" for month in range(1, 13))
    complete.extend(f"2011-{month:02d}" for month in range(1, 12))
    partial = ["2011-12"]
    expected_months = set(complete + partial)

    sheets = sorted(profile["sheets"].values(), key=lambda sheet: sheet["min_date"] or "")
    if len(sheets) != 2 or any(not sheet["min_date"] or not sheet["max_date"] for sheet in sheets):
        raise ValueError("Expected two non-empty Online Retail II worksheets")
    first, second = sheets
    if first["min_date"] != "2009-12-01" or max(s["max_date"] for s in sheets) != "2011-12-09":
        raise ValueError("Workbook date boundaries differ from the published UCI coverage")
    first_end = date.fromisoformat(first["max_date"])
    second_start = date.fromisoformat(second["min_date"])
    if (second_start - first_end).days > 1:
        raise ValueError("Gap between the Online Retail II worksheets")
    observed = {
        month
        for sheet in sheets
        for month, count in sheet["row_count_by_month"].items()
        if count > 0
    }
    if observed != expected_months:
        raise ValueError(
            f"Unexpected workbook months: missing={sorted(expected_months - observed)}, "
            f"extra={sorted(observed - expected_months)}"
        )
    return {
        "coverage": {
            "complete_months": complete,
            "partial_months": partial,
            "unknown_months": [],
        },
        "sheet_date_overlap": (
            {"start": second["min_date"], "end": min(first["max_date"], second["max_date"])}
            if second_start <= first_end
            else None
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--verify-uci-coverage", action="store_true")
    parser.add_argument("--verify-repeatability", action="store_true")
    args = parser.parse_args()
    if args.workbook.resolve() == args.output.resolve():
        parser.error("Workbook and output must be different files")
    try:
        if args.verify_repeatability:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=args.output.parent) as directory:
                first = Path(directory) / "first.csv"
                second = Path(directory) / "second.csv"
                profile = prepare(
                    args.workbook, first, verify_uci_coverage=args.verify_uci_coverage
                )
                repeated = prepare(
                    args.workbook, second, verify_uci_coverage=args.verify_uci_coverage
                )
                if profile != repeated:
                    raise ValueError("Workbook preparation produced different results on repeat")
                first.replace(args.output)
                profile["repeat_canonical_sha256"] = repeated["canonical_sha256"]
        else:
            profile = prepare(
                args.workbook, args.output, verify_uci_coverage=args.verify_uci_coverage
            )
    except (OSError, ValueError) as error:
        parser.exit(1, f"Preparation failed: {error}\n")
    print(json.dumps(profile, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
