"""Create a lossless projection of two official Iowa years onto the importer schema."""

import argparse
import io
import json
from pathlib import Path
from time import perf_counter
from zipfile import ZIP_DEFLATED, ZipFile

import pandas as pd

from integrity import sha


FIELDS = (
    "invoice_id", "ordered_on", "county_fips_code", "item_no", "store_no",
    "sales_bottles", "sales_dollars",
)


def build(root, output, receipt):
    manifest = json.loads((root / "docs/reproducibility/datasets.json").read_text(encoding="utf-8"))
    records = {entry["id"]: entry for entry in manifest["files"]}
    years = {}
    start = perf_counter()
    with ZipFile(output, "x", compression=ZIP_DEFLATED, compresslevel=3, allowZip64=True) as dest:
        for year in ("2019", "2020"):
            info = records[f"iowa-{year}"]
            source = root / info["path"]
            if sha(source) != info["sha256"]:
                raise ValueError(f"Official archive SHA-256 mismatch for {year}")
            header, count = True, 0
            with ZipFile(source) as origin, dest.open(f"iowa-{year}.csv", "w") as out:
                with io.TextIOWrapper(out, encoding="utf-8", newline="") as csv_output:
                    for member in origin.infolist():
                        if not member.filename.endswith(".csv"):
                            continue
                        with origin.open(member) as data:
                            chunks = pd.read_csv(
                                data, usecols=FIELDS, dtype=str, chunksize=100_000,
                                encoding="utf-8-sig", na_filter=False,
                            )
                            for chunk in chunks:
                                if not chunk.ordered_on.str.strip().str.startswith(year + "-").all():
                                    raise ValueError(f"Unexpected target period in {year} source")
                                count += len(chunk)
                                chunk.to_csv(
                                    csv_output, columns=FIELDS, index=False,
                                    header=header, lineterminator="\n",
                                )
                                header = False
            if count != info["records"]:
                raise ValueError(f"Unexpected row count for {year}: {count}")
            years[year] = {"rows": count, "source_sha256": info["sha256"]}
    with ZipFile(output) as validated:
        expanded = sum(info.file_size for info in validated.infolist())
    result = {
        "classification": "official_raw_transaction_rows_lossless_seven_field_projection",
        "years": years, "projection_seconds": round(perf_counter() - start, 3),
        "source_bytes": output.stat().st_size, "expanded_bytes": expanded,
        "sha256": sha(output), "expected_rows": sum(year["rows"] for year in years.values()),
    }
    with receipt.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(json.dumps(result))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    build(args.root.resolve(), args.output, args.receipt)
