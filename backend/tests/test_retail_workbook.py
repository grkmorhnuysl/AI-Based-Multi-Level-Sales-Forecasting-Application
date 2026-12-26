import csv
import json
import subprocess
import sys
from datetime import datetime

import pytest
from openpyxl import Workbook

from app.canonical_csv import validate_canonical_csv
from app.retail_workbook import prepare, uci_coverage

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
SOLD = (101, "00123", " Sample ", 3, datetime(2009, 12, 1, 23, 59), 0.1234, 12345.0, None)


def save_workbook(path, rows, *, second_sheet=False):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "First year"
    sheet.append(HEADERS)
    for row in rows:
        sheet.append(row)
    if second_sheet:
        sheet = workbook.create_sheet("Second year")
        sheet.append(("InvoiceNo", *HEADERS[1:5], "UnitPrice", "CustomerID", "Country"))
        sheet.append((*SOLD[:6], None, " UK "))
    workbook.save(path)


def test_overlap_matches_across_sheets_once_per_occurrence(tmp_path):
    source = tmp_path / "source.xlsx"
    book = Workbook()
    row = (*SOLD[:4], datetime(2010, 12, 9), *SOLD[5:])
    for sheet, copies in [(book.active, 2), (book.create_sheet(), 3)]:
        sheet.append(HEADERS)
        for _ in range(copies):
            sheet.append(row)
    sheet.append((*row[:5], 2, *row[6:]))
    book.save(source)
    profile = prepare(source, tmp_path / "sales.csv")
    assert profile["canonical_rows"] == 4
    assert profile["exclusions"] == {"cross_sheet_overlap": 2}
    assert [x["source_row"] for x in profile["excluded_rows"]] == [2, 3]
    assert all(x["source_sheet"] == sheet.title for x in profile["excluded_rows"])


def test_prepare_writes_repeatable_rows_and_profile(tmp_path):
    source = tmp_path / "retail.xlsx"
    cancelled = ("c101", *SOLD[1:3], -1, SOLD[4], 0, *SOLD[6:])
    zero_price = (*SOLD[:5], 0, *SOLD[6:])
    negative_quantity = (*SOLD[:3], -1, *SOLD[4:])
    save_workbook(source, [cancelled, SOLD, zero_price, negative_quantity], second_sheet=True)
    first = tmp_path / "first.csv"
    second = tmp_path / "second.csv"

    profile = prepare(source, first)
    assert profile == prepare(source, second)
    assert first.read_bytes() == second.read_bytes()
    assert validate_canonical_csv(first.read_bytes()).accepted
    assert profile["raw_rows"] == 5
    assert profile["canonical_rows"] == 2
    assert profile["excluded_rows"][0] == {
        "source_sheet": "First year",
        "source_row": 2,
        "reason": "cancelled_invoice",
    }
    assert profile["exclusions"] == {
        "cancelled_invoice": 1,
        "nonpositive_price": 1,
        "nonpositive_quantity": 1,
    }
    assert profile["sheets"]["First year"]["min_date"] == "2009-12-01"
    assert profile["sheets"]["Second year"]["missing"]["customer_id"] == 1
    with first.open(encoding="utf-8", newline="") as stream:
        first_sale, second_sale = csv.DictReader(stream)
    assert first_sale["source_row"] == "3"
    assert first_sale["product_id"] == "00123"
    assert first_sale["customer_id"] == "12345"
    assert first_sale["country"] == ""
    assert first_sale["revenue"] == "0.3702"
    assert second_sale["source_sheet"] == "Second year"
    assert second_sale["customer_id"] == ""
    assert second_sale["country"] == "UK"


@pytest.mark.parametrize(
    ("column", "value", "error"),
    [
        (4, "bad date", "Invalid InvoiceDate"),
        (1, None, "Missing StockCode"),
        (5, 0.12345, "Unit price exceeds four decimal places"),
        (6, 12345.5, "Invalid numeric identifier"),
    ],
)
def test_preparation_failure_preserves_existing_output(tmp_path, column, value, error):
    source = tmp_path / "retail.xlsx"
    invalid = list(SOLD)
    invalid[column] = value
    save_workbook(source, [SOLD, invalid])
    target = tmp_path / "retail.csv"
    target.write_bytes(b"previous result")

    with pytest.raises(ValueError, match=f"First year:3: {error}"):
        prepare(source, target)
    assert target.read_bytes() == b"previous result"


def coverage_profile():
    first_months = {"2009-12": 1}
    first_months.update({f"2010-{month:02d}": 1 for month in range(1, 13)})
    second_months = {"2010-12": 1}
    second_months.update({f"2011-{month:02d}": 1 for month in range(1, 13)})
    return {
        "sheets": {
            "first": {
                "min_date": "2009-12-01",
                "max_date": "2010-12-09",
                "row_count_by_month": first_months,
            },
            "second": {
                "min_date": "2010-12-01",
                "max_date": "2011-12-09",
                "row_count_by_month": second_months,
            },
        }
    }


def test_uci_coverage_includes_complete_months_and_reports_overlap():
    result = uci_coverage(coverage_profile())
    coverage = result["coverage"]
    assert len(coverage["complete_months"]) == 24
    assert coverage["complete_months"][0] == "2009-12"
    assert coverage["complete_months"][-1] == "2011-11"
    assert coverage["partial_months"] == ["2011-12"]
    assert result["sheet_date_overlap"] == {"start": "2010-12-01", "end": "2010-12-09"}


def test_uci_coverage_requires_every_month_and_contiguous_sheet_ranges():
    profile = coverage_profile()
    del profile["sheets"]["first"]["row_count_by_month"]["2010-06"]
    with pytest.raises(ValueError, match="missing=.*2010-06"):
        uci_coverage(profile)

    profile = coverage_profile()
    profile["sheets"]["second"]["min_date"] = "2010-12-11"
    with pytest.raises(ValueError, match="Gap between"):
        uci_coverage(profile)


def test_cli_publishes_output_after_repeat_verification(tmp_path):
    workbook = tmp_path / "retail.xlsx"
    target = tmp_path / "retail.csv"
    save_workbook(workbook, [SOLD])
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "app.retail_workbook",
            str(workbook),
            str(target),
            "--verify-repeatability",
        ],
        check=True,
        capture_output=True,
    )
    profile = json.loads(result.stdout)
    assert profile["canonical_sha256"] == profile["repeat_canonical_sha256"]
    assert validate_canonical_csv(target.read_bytes()).accepted
