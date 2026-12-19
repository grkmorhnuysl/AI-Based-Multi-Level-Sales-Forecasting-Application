# Veri kalitesi için yüklenen satışlardaki sorunları profiller. Tahmin değeri üretmez.
"""Read-only, identifier-free quality summary for positive-sales canonical data."""

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

from app.canonical_csv import COLUMNS, money_units, parse_date, positive_integer


def audit(path, profile):
    if profile["policy_version"] != "positive-sales-gbp-v1":
        raise ValueError("Quality audit requires positive-sales-gbp-v1; net revenue is separate")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != profile["canonical_sha256"]:
        raise ValueError("Canonical hash does not match source profile")
    coverage = profile["coverage"]
    groups = [set(coverage[key]) for key in ("complete_months", "partial_months", "unknown_months")]
    if any(groups[i] & groups[j] for i in range(3) for j in range(i)):
        raise ValueError("Overlapping month coverage")
    months = Counter()
    missing = Counter()
    missing_revenue = Counter()
    issues = Counter()
    seen = set()
    source_keys = set()
    total = revenue = duplicates = 0
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != COLUMNS:
            raise ValueError("Unexpected canonical columns")
        for row in reader:
            total += 1
            if None in row or any(value is None for value in row.values()):
                raise ValueError("Malformed canonical row")
            month = parse_date(row["sale_date"]).strftime("%Y-%m")
            months[month] += 1
            amount = money_units(row["revenue"])
            revenue += amount
            if positive_integer(row["quantity"]) * money_units(row["unit_price"]) != amount:
                issues["amount_mismatch"] += 1
            if row["invoice_no"].strip().upper().startswith("C"):
                issues["cancelled_invoice"] += 1
            source_key = (row["source_sheet"], row["source_row"])
            if source_key in source_keys:
                issues["duplicate_source_key"] += 1
            source_keys.add(source_key)
            # Content equality is suspicion only: never remove a transaction.
            content = tuple(
                row[key] for key in COLUMNS if key not in {"source_sheet", "source_row"}
            )
            fingerprint = hashlib.sha256(json.dumps(content).encode()).digest()
            duplicates += fingerprint in seen
            seen.add(fingerprint)
            for field in ("invoice_no", "product_id", "customer_id", "country"):
                if not row[field].strip():
                    missing[field] += 1
                    missing_revenue[field] += amount
    if total != profile["canonical_rows"]:
        raise ValueError("Canonical row count differs from profile")
    if profile["raw_rows"] != total + sum(profile["exclusions"].values()):
        raise ValueError("Source exclusion counts do not reconcile")
    observed = set(months)
    declared = set.union(*groups)
    all_months = observed | declared
    if all_months:
        start, end = min(all_months), max(all_months)
        year, month = map(int, start.split("-"))
        while f"{year:04d}-{month:02d}" <= end:
            all_months.add(f"{year:04d}-{month:02d}")
            year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return {
        "schema_version": "data-quality-v1",
        "canonical_sha256": digest,
        "policy_version": profile["policy_version"],
        "currency": "GBP" if profile["policy_version"] == "positive-sales-gbp-v1" else None,
        "currency_evidence": "source policy; canonical rows have no currency column",
        "rows": total,
        "revenue_gbp": f"{revenue // 10000}.{revenue % 10000:04d}",
        "source_exclusions": profile["exclusions"],
        "issues": dict(issues),
        "duplicate_content_suspicions": duplicates,
        "duplicate_action": "retain; no proven business transaction key",
        "unknown_identifiers": {
            field: {
                "rows": missing[field],
                "row_share": missing[field] / total if total else None,
                "revenue_share": missing_revenue[field] / revenue if revenue else None,
            }
            for field in ("invoice_no", "product_id", "customer_id", "country")
        },
        "months": {
            month: {
                "rows": months[month],
                "status": "complete"
                if month in groups[0]
                else "partial"
                if month in groups[1]
                else "unknown",
                "zero_sales": months[month] == 0 if month in groups[0] else None,
            }
            for month in sorted(all_months)
        },
        "demand_caveat": "Zero sales do not establish zero demand without stock evidence",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("canonical", type=Path)
    parser.add_argument("profile", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.canonical, json.loads(args.profile.read_text())), indent=2))


if __name__ == "__main__":
    main()
