"""Validate an Iowa holdout archive and score the locked forecasts once."""

import argparse
import csv
from datetime import UTC, datetime
from io import TextIOWrapper
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from iowa_history_experiment import SCOPES, read_json
from iowa_history_source import COLUMNS, aggregate, digest, normalized, write_json
from iowa_phase_five import CONTRACT, ROOT, score_fold


def verify_forecast_lock(out, year):
    path = out / f"seal-{year}.json"
    if (out / f"opening-{year}.json").exists() or (out / f"scores-{year}.json").exists():
        raise FileExistsError(f"The phase-five {year} test has already been opened")
    lock = read_json(path)
    for relative, expected in lock["sha256"].items():
        if digest(ROOT / relative) != expected:
            raise ValueError(f"Changed sealed file: {relative}")
    return path, lock


def audit_archive(path, year, expected_rows, catalog):
    catalog_html = catalog.read_text(encoding="utf-8")
    count_marker = f'>{expected_rows}</div>'
    if f"Iowa Liquor Sales, {year}" not in catalog_html or count_marker not in catalog_html:
        raise ValueError("Official catalog snapshot does not contain the expected annual count")
    start_hash = digest(path)
    count = 0
    months = set()
    with ZipFile(path) as archive:
        entries = [entry for entry in archive.infolist() if not entry.is_dir()]
        if not entries or len({entry.filename for entry in entries}) != len(entries):
            raise ValueError("Archive has no data members or repeats member names")
        for entry in entries:
            if not entry.filename.endswith(".csv"):
                raise ValueError(f"Unexpected archive member: {entry.filename}")
            # Iterating each member to EOF also exercises zipfile's CRC check.
            with TextIOWrapper(archive.open(entry), encoding="utf-8-sig", newline="") as stream:
                records = csv.reader(stream, strict=True)
                header = next(records)
                if len(set(header)) != len(header) or not set(COLUMNS).issubset(header):
                    raise ValueError("CSV does not have the required case-sensitive fields")
                date_column = header.index("ordered_on")
                for record in records:
                    if len(record) != len(header):
                        raise ValueError("Malformed Iowa CSV record")
                    count += 1
                    day = record[date_column].strip()
                    if len(day) != 10 or day[:4] != year:
                        raise ValueError("Dates outside annual export or malformed")
                    months.add(day[:7])
    expected_months = [f"{year}-{month:02}" for month in range(1, 13)]
    if count != expected_rows or sorted(months) != expected_months or digest(path) != start_hash:
        raise ValueError(f"Incomplete or changed {year} archive: {count:,} of {expected_rows:,} rows")
    return {"archive_sha256": start_hash, "bytes": path.stat().st_size, "raw_rows": count,
            "months": expected_months, "catalog_sha256": digest(catalog), "members": len(entries)}


def load_forecasts(path):
    result = {scope: {} for scope in SCOPES}
    with np.load(path, allow_pickle=False) as forecasts:
        for key in forecasts.files:
            scope, cohort, arm = key.split(".", 2)
            if arm == "ids":
                prefix = f"{scope}.{cohort}."
                arrays = {name.removeprefix(prefix): forecasts[name] for name in forecasts.files
                          if name != key and name.startswith(prefix)}
                result[scope][cohort] = forecasts[key], arrays
    return result


def run(out, year, action):
    lock_path, lock = verify_forecast_lock(out, year)
    spec = read_json(CONTRACT)
    plan = spec["holdouts"][year]
    path = out / "holdouts" / year / f"iowa-{year}.zip"
    catalog = out / "sources/iowa" / f"{plan['dataset_id']}-catalog.html"
    if action == "verify-lock":
        return
    receipt = out / f"archive-{year}.json"
    if action == "audit":
        write_json(receipt, audit_archive(path, year, plan["expected_raw_rows"], catalog))
        return
    evidence = read_json(receipt)
    if (evidence["archive_sha256"] != digest(path) or evidence["catalog_sha256"] != digest(catalog)
            or evidence["raw_rows"] != plan["expected_raw_rows"] or evidence["months"] != lock["months"]):
        raise ValueError("Archive differs from the integrity receipt")
    write_json(out / f"opening-{year}.json", {"opened_at_utc": datetime.now(UTC).isoformat(),
                                            "seal_sha256": digest(lock_path), "archive": evidence})
    gross, quality, _ = normalized(path, int(year))
    if quality["export_rows"] != evidence["raw_rows"]:
        raise ValueError("Changed raw row count between audit and scoring")
    table = aggregate(gross)
    forecast_set = load_forecasts(out / f"forecasts-{year}.npz")
    result = {"months": lock["months"], "selected_on_development": lock["selected_on_development"],
              "quality": quality, "scopes": score_fold(table, lock["months"], forecast_set, spec),
              "archive_sha256": evidence["archive_sha256"]}
    write_json(out / f"scores-{year}.json", result)
    if year == "2024":
        table.to_csv(out / "training-2024-monthly.csv", index=False, mode="x")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("verify-lock", "audit", "open"))
    parser.add_argument("directory", type=Path)
    parser.add_argument("year", choices=("2024", "2025"))
    args = parser.parse_args()
    run(args.directory.resolve(), args.year, args.action)


if __name__ == "__main__":
    main()
