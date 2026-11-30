"""Check whether reported Brazilian purchases support a dated single-supplier pilot."""

import argparse
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from zipfile import ZipFile

FIRST = date(2021, 1, 1)
CUTOFF = date(2022, 12, 31)


def day(value):
    day_number, month, year = map(int, value.split("/"))
    return date(year, month, day_number)


def rows(path):
    with ZipFile(path) as archive:
        (member,) = [name for name in archive.namelist() if name.endswith(".csv")]
        with io.TextIOWrapper(
            archive.open(member), encoding="utf-8-sig", newline=""
        ) as text:
            yield from csv.DictReader(text, delimiter=";")


def eligible(buckets):
    return sum(
        len(months) >= 6 and min(months) == "2022-01" for months in buckets.values()
    )


def profile(paths):
    counters, hashes = Counter(), {}
    month_counts, delays = Counter(), Counter()
    totals, timely_totals = Counter(), Counter()
    groups = defaultdict(
        lambda: [set(), defaultdict(set), defaultdict(set), defaultdict(set)]
    )
    seen = set()
    value = Counter()
    for path in paths:
        with path.open("rb") as source:
            hashes[path.name] = hashlib.file_digest(source, "sha256").hexdigest()
        for row in rows(path):
            counters["input"] += 1
            try:
                order_day = day(row["dt_compra"])
            except ValueError:
                counters["invalid_purchase_date"] += 1
                continue
            if not FIRST <= order_day <= CUTOFF:
                counters["outside_development_dates"] += 1
                continue
            key = row["co_seq_bps"]
            if not key or key in seen:
                counters["missing_or_repeated_record_id"] += 1
                continue
            seen.add(key)
            try:
                amount = Decimal(row["vl_preco_total"])
                qty = Decimal(row["qt_medicamento"])
                price = Decimal(row["vl_preco_unitario"])
            except InvalidOperation:
                counters["non_numeric_value"] += 1
                continue
            supplier, buyer = row["cnpj_fornecedor"], row["cnpj_instituicao"]
            product = (row["co_catmat"], row["un_fornecimento"])
            region = row["sg_uf"]
            if qty <= 0 or price <= 0 or amount <= 0:
                counters["nonpositive_value"] += 1
                continue
            if not all((supplier, buyer, *product, region)):
                counters["missing_dimension"] += 1
                continue
            if abs(qty * price - amount) > Decimal("0.01"):
                counters["value_mismatch"] += 1
                continue
            value["reconciled"] += amount
            key = order_day.isoformat()[:7]
            month_counts[key] += 1
            totals[supplier] += amount
            try:
                entry_day = day(row["dt_insercao"])
            except ValueError:
                counters["unknown_reporting_date"] += 1
                value["unknown_reporting_date"] += amount
                continue
            delay = (entry_day - order_day).days
            if delay < 0:
                counters["before_purchase_insertion"] += 1
                continue
            delays[delay] += 1
            if entry_day > CUTOFF:
                counters["after_training_cutoff"] += 1
                value["late"] += amount
                continue
            timely_totals[supplier] += amount
            months, products, buyers, regions = groups[supplier]
            months.add(key)
            if order_day.year == 2022:
                products[product].add(key)
                buyers[buyer].add(key)
                regions[region].add(key)
    covered = []
    for supplier, (months, products, buyers, regions) in groups.items():
        counts = eligible(products), eligible(buyers), eligible(regions)
        if len(months) == 24:
            covered.append(
                (supplier, counts, float(timely_totals[supplier] / totals[supplier]))
            )
    covered.sort(key=lambda item: (-min(item[1][:2]), -sum(item[1]), item[0]))
    candidates = [
        {
            "supplier_sha256": hashlib.sha256(supplier.encode()).hexdigest(),
            "eligible_products_buyers_regions": counts,
            "as_of_purchase_value_fraction": timely,
        }
        for supplier, counts, timely in covered[:5]
    ]
    return {
        "source_sha256": hashes,
        "checks": dict(counters),
        "rows_by_purchase_month": dict(sorted(month_counts.items())),
        "registration_delay_days": {
            "0_to_30": sum(n for lag, n in delays.items() if lag <= 30),
            "31_to_365": sum(n for lag, n in delays.items() if 30 < lag <= 365),
            "over_365": sum(n for lag, n in delays.items() if lag > 365),
        },
        "value_reported_after_cutoff_fraction": float(
            value["late"] / value["reconciled"]
        ),
        "value_unknown_reporting_date_fraction": float(
            value["unknown_reporting_date"] / value["reconciled"]
        ),
        "suppliers_with_all_24_months_as_of": len(covered),
        "suppliers_with_20_products_20_buyers_2_regions_and_half_value": sum(
            a >= 20 and b >= 20 and c >= 2 and share >= 0.5
            for _, (a, b, c), share in covered
        ),
        "development_candidates": candidates,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("sources", type=Path, nargs=2)
    args = parser.parse_args()
    result = profile(args.sources)
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
