"""Profile bounded prefixes of official order exports without persisting identifiable rows."""

import argparse
import csv
import hashlib
import io
import json
import statistics
import struct
import zlib
from collections import Counter
from datetime import datetime
from decimal import Decimal, InvalidOperation
from itertools import islice
from pathlib import Path
from urllib.request import Request, urlopen

SOURCE = "https://transparenciachc.blob.core.windows.net/oc-da"
MONTHS = ("2019-3", "2019-4", "2019-5", "2020-3")
PREFIX = 512 * 1024
DECOMPRESSED_LIMIT = 16 * 1024 * 1024
DATES = ("FechaCreacion", "FechaEnvio", "FechaAceptacion", "fechaUltimaModificacion")
AMOUNTS = ("cantidad", "precioNeto", "totalLineaNeto")


def read_prefix(month):
    url = f"{SOURCE}/{month}.zip"
    request = Request(url, headers={"Range": f"bytes=0-{PREFIX - 1}"})
    with urlopen(request, timeout=25) as response:
        byte_range = response.headers.get("Content-Range", "")
        if response.status != 206 or not byte_range.startswith(
            f"bytes 0-{PREFIX - 1}/"
        ):
            raise ValueError(f"Archive did not honor the bounded range for {month}")
        raw = response.read(PREFIX + 1)
        version = {
            "url": url,
            "compressed_archive_bytes": int(byte_range.split("/")[1]),
            "etag": response.headers.get("ETag"),
            "prefix_sha256": hashlib.sha256(raw).hexdigest(),
        }
    if len(raw) != PREFIX or raw[:4] != b"PK\x03\x04":
        raise ValueError(f"Unexpected ZIP prefix for {month}")
    flags, method = struct.unpack_from("<HH", raw, 6)
    filename, extra = struct.unpack_from("<HH", raw, 26)
    if method != 8 or flags & 1 or not raw[30 : 30 + filename].endswith(b".csv"):
        raise ValueError(f"Expected an unencrypted, deflated CSV for {month}")
    content = zlib.decompressobj(-15).decompress(
        raw[30 + filename + extra :], DECOMPRESSED_LIMIT
    )
    try:
        string = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        string = content.decode("cp1252", errors="replace")
    return version, csv.DictReader(
        io.StringIO(string.rsplit("\n", 1)[0]), delimiter=";"
    )


def parsed_date(value):
    value = value.split()[0].split("T")[0]
    for form in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(value, form).date()
        except ValueError:
            continue
    return None


def parsed_number(value):
    try:
        result = Decimal(value.replace(",", "."))
    except InvalidOperation:
        return None
    return result if result.is_finite() else None


def summarize(reader):
    fields = (
        "ID",
        "IDItem",
        "CodigoProveedor",
        "CodigoOrganismoPublico",
        "codigoProductoONU",
        "RegionUnidadCompra",
        "Estado",
        "TipoMonedaOC",
        "monedaItem",
        *AMOUNTS,
        *DATES,
    )
    if reader.fieldnames is None or not set(fields) <= set(reader.fieldnames):
        raise ValueError("Order export lacks a sampled field")
    filled, statuses, currencies, checks = Counter(), Counter(), Counter(), Counter()
    orders, keys, suppliers, buyers, products, links = (
        set(),
        set(),
        set(),
        set(),
        set(),
        set(),
    )
    quantities_by_link = {}
    for row in islice(reader, 5000):
        if None in row or any(row[field] is None for field in fields):
            checks["truncated_or_irregular_lines"] += 1
            continue
        row = {field: row[field].strip() for field in fields}
        checks["lines"] += 1
        filled.update(field for field in fields if row[field])
        supplier, buyer, product = (row[f] for f in fields[2:5])
        if supplier:
            suppliers.add(supplier)
        if buyer:
            buyers.add(buyer)
        if product:
            products.add(product)
        if supplier and buyer and product:
            links.add((supplier, buyer, product))
        if row["ID"]:
            orders.add(row["ID"])
        key = row["ID"], row["IDItem"]
        if all(key):
            checks["repeated_order_line_keys"] += key in keys
            keys.add(key)
        statuses[row["Estado"]] += 1
        currencies[row["monedaItem"]] += 1
        if row["TipoMonedaOC"] and row["monedaItem"]:
            checks["header_line_currency_comparable"] += 1
            checks["header_line_currency_mismatch"] += (
                row["TipoMonedaOC"] != row["monedaItem"]
            )
        dates = [parsed_date(row[field]) if row[field] else None for field in DATES]
        for field, value in zip(DATES, dates, strict=True):
            if value is not None and value.year > 1900:
                checks[f"valid_{field}"] += 1
        _, sent, accepted, changed = dates
        if sent and accepted and min(sent.year, accepted.year) > 1900:
            checks["acceptance_after_send"] += accepted > sent
            checks["acceptance_before_send"] += accepted < sent
        if sent and changed and min(sent.year, changed.year) > 1900:
            checks["last_change_after_send"] += changed > sent
        qty, price, total = (parsed_number(row[field]) for field in AMOUNTS)
        if qty is not None and qty > 0 and supplier and buyer and product:
            quantities_by_link.setdefault((supplier, buyer, product), []).append(
                float(qty)
            )
        if qty is not None and price is not None and total is not None:
            checks["line_arithmetic_comparable"] += 1
            checks["nonpositive_quantity"] += qty <= 0
            checks["quantity_price_mismatch"] += abs(qty * price - total) > Decimal(
                "0.01"
            )

    if not orders:
        raise ValueError("The sample has no purchase orders")
    variation = [
        statistics.pstdev(values) / statistics.mean(values)
        for values in quantities_by_link.values()
        if len(values) >= 3
    ]
    return {
        "columns": reader.fieldnames,
        "filled": dict(filled),
        "checks": dict(checks),
        "statuses": dict(statuses),
        "line_currencies": dict(currencies),
        "quantity_line_cv_median_for_links_with_3_plus_lines": (
            statistics.median(variation) if variation else None
        ),
        "links_with_3_plus_positive_quantity_lines": len(variation),
        "unique": {
            "orders": len(orders),
            "suppliers": len(suppliers),
            "buyers": len(buyers),
            "unspsc": len(products),
            "supplier_buyer_unspsc": len(links),
        },
    }, (suppliers, buyers, products, links)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    samples, identity_sets = {}, []
    for month in MONTHS:
        version, reader = read_prefix(month)
        profile, identities = summarize(reader)
        samples[month] = {**version, **profile}
        identity_sets.append(identities)
    keys = ("suppliers", "buyers", "unspsc", "supplier_buyer_unspsc")
    result = {
        "classification": "nonrandom_development_sample_schema_and_quality_only",
        "prefix_bytes_transferred": PREFIX * len(MONTHS),
        "samples": samples,
        "observed_in_every_sample": {
            label: len(set.intersection(*sets))
            for label, sets in zip(keys, zip(*identity_sets, strict=True), strict=True)
        },
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
