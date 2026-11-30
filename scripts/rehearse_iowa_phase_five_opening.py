"""Exercise both Iowa opening paths using synthetic sales on the frozen ID sets."""

import argparse
import csv
import shutil
import subprocess
import sys
from copy import deepcopy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np

import iowa_phase_five as phase
import iowa_phase_five_holdout as holdout
from iowa_history_experiment import SCOPES, read_json
from iowa_history_source import COLUMNS, digest, write_json


def expect_raises(error_type, operation, *args):
    try:
        operation(*args)
    except error_type:
        return
    raise RuntimeError(f"{operation.__name__} unexpectedly accepted the rehearsal input")


def sample_ids(forecast_path, previous_path):
    forecasts = holdout.load_forecasts(forecast_path)
    with np.load(previous_path, allow_pickle=False) as previous:
        return {scope: sorted(set(previous[f"{scope}.ids"]).intersection(
            *(set(ids) for ids, _ in forecasts[scope].values())))[:3] for scope in SCOPES[1:]}


def sample_archive(path, year, ids):
    if any(len(values) < 3 for values in ids.values()):
        raise ValueError("Expected three synthetic sale IDs shared by the original and new cohorts")
    contents = StringIO(newline="")
    writer = csv.writer(contents)
    writer.writerow(COLUMNS)
    for month in range(1, 13):
        for index in range(3):
            writer.writerow([f"synthetic-{year}-{month}-{index}", f"{year}-{month:02}-15",
                             *(ids[name][index] for name in SCOPES[1:]), 20, month, month * 20])
    with ZipFile(path, "x") as archive:
        archive.writestr("synthetic-sales.csv", contents.getvalue())
    return 36


def run_phase_five(research, sandbox, ids):
    for name in ("seal-2024.json", "forecasts-2024.npz", "development-summary.json",
                 "development-scores.json", "prior-access-2025.json"):
        shutil.copyfile(research / name, sandbox / name)
    alfred = sandbox / "sources/alfred"
    alfred.mkdir(parents=True)
    for component in (research / "sources/alfred").glob("*-2024-12-31.csv"):
        shutil.copyfile(component, alfred / component.name)
    catalog = sandbox / "sources/iowa"
    catalog.mkdir(parents=True)
    for year in ("2024", "2025"):
        plan = read_json(phase.CONTRACT)["holdouts"][year]
        target = sandbox / "holdouts" / year / f"iowa-{year}.zip"
        target.parent.mkdir(parents=True)
        rows = sample_archive(target, year, ids)
        (catalog / f"{plan['dataset_id']}-catalog.html").write_text(
            f"Iowa Liquor Sales, {year} ><div>{rows}</div>", encoding="utf-8")

    # Only fixture row totals and catalog bytes differ from the frozen scoring inputs.
    # The real seal and its publisher count remain available at their original paths.
    fixture_spec = deepcopy(read_json(phase.CONTRACT))
    for year in ("2024", "2025"):
        fixture_spec["holdouts"][year]["expected_raw_rows"] = rows

    def fixture_read(path):
        return fixture_spec if path == phase.CONTRACT else read_json(path)

    expect_raises(FileNotFoundError, holdout.run, sandbox, "2025", "verify-lock")
    with patch.object(holdout, "read_json", side_effect=fixture_read):
        expect_raises(FileNotFoundError, holdout.run, sandbox, "2024", "open")
        holdout.run(sandbox, "2024", "audit")
        fixture = sandbox / "holdouts/2024/iowa-2024.zip"
        clean_bytes = fixture.read_bytes()
        fixture.write_bytes(clean_bytes + b"hash sentinel")
        expect_raises(ValueError, holdout.run, sandbox, "2024", "open")
        if (sandbox / "opening-2024.json").exists():
            raise RuntimeError("Archive hash failure consumed the 2024 fixture opening")
        fixture.write_bytes(clean_bytes)
        holdout.run(sandbox, "2024", "open")
        expect_raises(FileExistsError, holdout.run, sandbox, "2024", "open")
        # Reuse the authentic development panel and historical evidence. The synthetic
        # 2024 training panel comes exclusively from the fixture opening above.
        with patch.object(phase, "source_panel", return_value=phase.source_panel(research)):
            phase.seal(sandbox, "2025")
        holdout.run(sandbox, "2025", "audit")
        holdout.run(sandbox, "2025", "open")
        expect_raises(FileExistsError, holdout.run, sandbox, "2025", "open")

    years = {}
    for year in ("2024", "2025"):
        scores = read_json(sandbox / f"scores-{year}.json")
        expected_months = [f"{year}-{month:02}" for month in range(1, 13)]
        if scores["quality"]["export_rows"] != rows or scores["months"] != expected_months:
            raise RuntimeError(f"{year} fixture score has the wrong geometry")
        years[year] = {"scopes": sorted(scores["scopes"]), "months": len(expected_months),
                       "cohort_scores": sum(len(cohorts) for cohorts in scores["scopes"].values()),
                       "row_count": rows, "duplicate_open_rejected": True}
    return years


def run_original(sandbox, ids):
    original = phase.LATE
    frozen = original / "frozen-code/scripts/iowa_history_experiment.py"
    seal = read_json(original / "seal.json")
    sandbox.mkdir()
    for name in ("seal.json", *seal["evidence_sha256"]):
        shutil.copyfile(original / name, sandbox / name)
    rows = sample_archive(sandbox / "iowa-2024.zip", "2024", ids)
    command = [sys.executable, str(frozen), "test", str(sandbox)]
    subprocess.run(command, check=True)
    reopening = subprocess.run(command, capture_output=True, text=True)
    if not reopening.returncode or "The reserved test has already been opened" not in reopening.stderr:
        raise RuntimeError("The original 2024 scorer did not reject the second fixture opening")
    scores = read_json(sandbox / "test-scores.json")
    if scores["quality"]["export_rows"] != rows or len(scores["target_months"]) != 12:
        raise RuntimeError("The original 2024 fixture score has the wrong geometry")
    return {"scopes": sorted(scores["scopes"]), "months": len(scores["target_months"]),
            "row_count": rows, "duplicate_open_rejected": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    parser.add_argument("evidence", type=Path)
    arguments = parser.parse_args()
    research = arguments.research.resolve()
    original_lock = phase.LATE / "seal.json"
    new_lock, _ = holdout.verify_forecast_lock(research, "2024")
    locks = {"original_2024": digest(original_lock), "phase_five_2024": digest(new_lock)}
    ids = sample_ids(research / "forecasts-2024.npz", phase.LATE / "sealed-forecasts.npz")
    with TemporaryDirectory(prefix="synthetic-opening-", dir=research) as temporary:
        sandbox = Path(temporary)
        original = run_original(sandbox / "original", ids)
        fifth = run_phase_five(research, sandbox, ids)
    holdout.verify_forecast_lock(research, "2024")
    if digest(original_lock) != locks["original_2024"] or digest(new_lock) != locks["phase_five_2024"]:
        raise RuntimeError("The reserved forecast locks changed during rehearsal")
    write_json(arguments.evidence, {"classification": "synthetic_rehearsal_no_holdout_sales",
        "forecast_lock_sha256": locks, "original_2024": original, "phase_five": fifth,
        "blocked_2024_open_before_audit": True, "blocked_2024_open_after_archive_hash_change": True,
        "blocked_2025_without_seal": True})


if __name__ == "__main__":
    main()
