# dataset_import öncesinde tarih, miktar ve para alanlarını doğrular. Parasal hesaplar tam sayı
# ölçeğinde yapılır.
"""Validate the canonical CSV before any sales are written."""

import csv
import io
import re
from dataclasses import dataclass
from datetime import date

COLUMNS = (
    "sale_date",
    "invoice_no",
    "product_id",
    "customer_id",
    "country",
    "quantity",
    "unit_price",
    "revenue",
    "source_sheet",
    "source_row",
    "description",
)
MAX_REPORTED_ISSUES = 250


@dataclass(frozen=True)
class CsvIssue:
    row: int
    field: str
    reason: str
    source_sheet: str | None
    source_row: str | None
    code: str = "InvalidField"


@dataclass(frozen=True)
class CsvValidation:
    total_count: int
    valid_count: int
    issue_count: int
    issues: tuple[CsvIssue, ...]

    @property
    def accepted(self) -> bool:
        return self.issue_count == 0


def parse_date(value: str) -> date:
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("Expected YYYY-MM-DD")
    return date.fromisoformat(value)


def positive_integer(value: str) -> int:
    if not re.fullmatch(r"[0-9]+", value):
        raise ValueError("Expected a positive integer")
    result = int(value)
    if result == 0:
        raise ValueError("Expected a positive integer")
    return result


def parse_source_row(value: str) -> int:
    result = positive_integer(value)
    if result > 2**63 - 1:
        raise ValueError("Source row exceeds the supported range")
    return result


def money_units(value: str) -> int:
    if not re.fullmatch(r"[0-9]{1,16}(\.[0-9]{1,4})?", value):
        raise ValueError("Expected a positive decimal with at most four fractional digits")
    whole, _, fraction = value.partition(".")
    result = int(whole + fraction.ljust(4, "0"))
    if result == 0:
        raise ValueError("Expected a positive decimal")
    return result


def validate_canonical_csv(raw: bytes) -> CsvValidation:
    issues: list[CsvIssue] = []
    issue_count = total_count = valid_count = 0

    def report(
        row: int,
        field: str,
        reason: str,
        record: dict[str, str] | None = None,
        *,
        code: str = "InvalidField",
    ) -> None:
        nonlocal issue_count
        issue_count += 1
        if len(issues) < MAX_REPORTED_ISSUES:
            source = record or {}
            issues.append(
                CsvIssue(
                    row, field, reason, source.get("source_sheet"), source.get("source_row"), code
                )
            )

    try:
        decoded = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        report(1, "file", "Invalid UTF-8", code="InvalidEncoding")
        return CsvValidation(0, 0, issue_count, tuple(issues))

    reader = csv.reader(io.StringIO(decoded, newline=""), strict=True)
    row_number = 1
    source_keys: set[tuple[str, int]] = set()
    try:
        if tuple(next(reader, ())) != COLUMNS:
            report(
                1, "header", "Expected canonical columns in contract order", code="InvalidHeader"
            )
            return CsvValidation(0, 0, issue_count, tuple(issues))

        while True:
            row_number = reader.line_num + 1
            values = next(reader, None)
            if values is None:
                break
            total_count += 1
            if len(values) != len(COLUMNS):
                report(row_number, "row", "Unexpected column count")
                continue

            initial_issue_count = issue_count
            row = dict(zip(COLUMNS, values, strict=True))
            for field, value in row.items():
                if "\x00" in value:
                    report(row_number, field, "NUL characters are not allowed", row)
            for field in ("invoice_no", "product_id", "source_sheet"):
                if not row[field].strip():
                    report(row_number, field, "Required field is empty", row)
            if row["invoice_no"].strip().upper().startswith("C"):
                report(row_number, "invoice_no", "Cancelled invoice", row)
            try:
                parse_date(row["sale_date"])
            except ValueError:
                report(row_number, "sale_date", "Expected a valid YYYY-MM-DD date", row)

            numbers: dict[str, int] = {}
            for field, parse in (
                ("quantity", positive_integer),
                ("source_row", parse_source_row),
                ("unit_price", money_units),
                ("revenue", money_units),
            ):
                try:
                    numbers[field] = parse(row[field])
                except ValueError as error:
                    report(row_number, field, str(error), row)
            if {"quantity", "unit_price", "revenue"} <= numbers.keys():
                if numbers["quantity"] * numbers["unit_price"] != numbers["revenue"]:
                    report(row_number, "revenue", "Expected quantity multiplied by unit_price", row)
            if "source_row" in numbers and row["source_sheet"].strip():
                key = (row["source_sheet"].strip(), numbers["source_row"])
                if key in source_keys:
                    report(
                        row_number,
                        "source_row",
                        "Duplicate source sheet and row",
                        row,
                        code="DuplicateSourceRow",
                    )
                source_keys.add(key)
            if issue_count == initial_issue_count:
                valid_count += 1
    except csv.Error:
        total_count += 1
        report(row_number, "row", "Malformed CSV", code="MalformedCsv")

    if total_count == 0 and issue_count == 0:
        report(1, "file", "Expected at least one sale")

    return CsvValidation(total_count, valid_count, issue_count, tuple(issues))
