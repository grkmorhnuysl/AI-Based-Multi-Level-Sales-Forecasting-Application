"""Run the separately authorized, data-quality-limited Jan–Aug 2025 holdout."""

import argparse
import csv
from datetime import UTC, date, datetime
from io import TextIOWrapper
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
import pandas as pd

from iowa_history_experiment import SCOPES, read_json
from iowa_history_source import COLUMNS, aggregate, digest, normalized, write_json
from iowa_phase_five import CONTRACT, EARLY, LATE, matrix, score_fold
from iowa_phase_five_diagnostics import interval_metrics
from iowa_phase_five_holdout import load_forecasts, verify_forecast_lock

MONTHS = [f"2025-{month:02}" for month in range(1, 9)]
PROBABILITIES = (0.8, 0.95)
BASELINE = "12/seasonal_naive"
CLASSIFICATION = "independent_2025_jan_aug_data_quality_limited_8_month_test"


def verify_inputs(out, raw):
    lock_path, lock = verify_forecast_lock(out, "2025")
    structural = read_json(out / "full-record-audit-2025.json")
    if (lock["months"][:8] != MONTHS or structural["forecast_seal_sha256"] != digest(lock_path)
            or structural["archive_sha256"] != digest(raw)):
        raise ValueError("The source or 2025 forecast differs from the documented evidence")
    members = structural["by_member"]
    extra = members[-1]
    if (len(members) != 5 or extra["raw_rows"] != extra["repeated_within_member"] + extra["matched_prior_members"]
            or sum(member["raw_rows"] for member in members[:-1]) != structural["publisher_rows"]):
        raise ValueError("The documented fifth-member repeat does not reconcile to the catalog")
    return lock_path, lock, structural


def prepare(out, raw, run):
    lock_path, lock, structural = verify_inputs(out, raw)
    development = read_json(out / "intervals-development.json")
    interval_path = out / "intervals-2024.npz"
    point24_path = out / "forecasts-2024.npz"
    seal24_path = out / "seal-2024.json"
    actual24 = read_json(out / "opening-2024.json")
    seal24 = read_json(seal24_path)
    if (development["forecast_bounds_sha256"] != digest(interval_path)
            or development["phase_five_2024_seal_sha256"] != digest(seal24_path)
            or actual24["seal_sha256"] != digest(seal24_path)
            or not any(Path(key).name == point24_path.name and value == digest(point24_path)
                       for key, value in seal24["sha256"].items())
            or datetime.fromisoformat(development["created_at_utc"]) >= datetime.fromisoformat(actual24["opened_at_utc"])):
        raise ValueError("Cannot authenticate the pre-2024 development interval calibration")
    if lock["selected_on_development"] != seal24["selected_on_development"]:
        raise ValueError("Calibration and 2025 point forecasts have different model choices")
    past = load_forecasts(point24_path)
    frozen = load_forecasts(out / "forecasts-2025.npz")
    bounds, multipliers = {}, {}
    with np.load(interval_path, allow_pickle=False) as interval24:
        for scope in SCOPES:
            previous_ids, predictions = past[scope]["primary"]
            ids, forecasts = frozen[scope]["primary"]
            if not np.array_equal(previous_ids, interval24[f"{scope}.ids"]):
                raise ValueError(f"Mismatching calibration IDs for {scope}")
            method = lock["selected_on_development"][scope]
            previous_point, point = predictions[method], forecasts[method]
            old_scale = np.maximum(previous_point.mean(axis=0), 1)
            new_scale = np.maximum(point.mean(axis=0), 1)
            multipliers[scope] = {}
            bounds[f"{scope}.ids"] = ids
            for probability in PROBABILITIES:
                upper = interval24[f"{scope}.{probability}.upper"]
                lower = interval24[f"{scope}.{probability}.lower"]
                ratio = (upper - previous_point) / old_scale
                factors = [float(np.median(ratio[:6])), float(np.median(ratio[6:]))]
                recovered = np.repeat(factors, 6)[:, None]
                if (min(factors) < 0 or not np.allclose(ratio, recovered, rtol=1e-11, atol=1e-11)
                        or not np.allclose(lower, np.maximum(previous_point - recovered * old_scale, 0))):
                    raise ValueError(f"Cannot recover the original interval multipliers for {scope}")
                width = recovered * new_scale
                bounds[f"{scope}.{probability}.lower"] = np.maximum(point - width, 0)[:8]
                bounds[f"{scope}.{probability}.upper"] = (point + width)[:8]
                multipliers[scope][str(probability)] = factors
    run.mkdir()
    limit = run / "intervals-2025-jan-aug.npz"
    with limit.open("xb") as stream:
        np.savez_compressed(stream, **bounds)
    evidence = [Path(__file__).resolve(), CONTRACT, lock_path, out / "forecasts-2025.npz", seal24_path,
                point24_path, interval_path, out / "intervals-development.json", out / "opening-2024.json",
                out / "full-record-audit-2025.json", out / "scores-2024.json", out / "training-2024-monthly.csv",
                EARLY / "test-scores.json", LATE / "test-scores.json", limit]
    write_json(run / "evaluation-seal.json", {
        "classification": CLASSIFICATION, "sealed_at_utc": datetime.now(UTC).isoformat(), "months": MONTHS,
        "forecast_seal_sha256": digest(lock_path), "source_zip_sha256": structural["archive_sha256"],
        "excluded_repeat_member": structural["by_member"][-1]["member"],
        "window_rule": "User-authorized January through August window based only on structural invoice-ID defects in September through December. Quarantine the source and all other months.",
        "metrics_rule": "Use frozen point forecasts and cohort IDs, matched to seasonal naive and scoped to gross positive USD. Archived previous-year comparisons use the corresponding original cohorts and months.",
        "interval_rule": "Recover the existing development quantiles from the hashed pre-2024 forecast bounds. Apply 1–6 and 7–12 multipliers to the 12-month frozen 2025 forecast mean floored at USD 1, then retain the first eight bounds. No realized 2025 data or training.",
        "interval_group_multipliers": multipliers, "sealed_sha256": {str(path): digest(path) for path in evidence},
    })


def validate(out, raw, run):
    lock_path, lock, structural = verify_inputs(out, raw)
    protocol_path = run / "evaluation-seal.json"
    protocol = read_json(protocol_path)
    if (protocol["forecast_seal_sha256"] != digest(lock_path) or protocol["months"] != MONTHS
            or protocol["source_zip_sha256"] != structural["archive_sha256"]):
        raise ValueError("The partial-test seal does not refer to the current source and frozen forecasts")
    for path, expected in protocol["sealed_sha256"].items():
        if digest(Path(path)) != expected:
            raise ValueError(f"Changed evidence: {path}")
    return lock, structural, protocol_path


def audit(out, raw, run):
    _, structural, protocol_path = validate(out, raw, run)
    destination = run / "iowa-2025-jan-aug.zip"
    kept = {month: 0 for month in MONTHS}
    discarded = 0
    checked = []
    with ZipFile(raw) as source, ZipFile(destination, "x", compression=ZIP_DEFLATED, compresslevel=1) as target:
        with TextIOWrapper(target.open("iowa-2025-jan-aug.csv", "w"), encoding="utf-8", newline="") as output:
            writer = csv.writer(output)
            original_header = None
            if sorted(source.namelist()) != [member["member"] for member in structural["by_member"]]:
                raise ValueError("Unexpected members in documented source ZIP")
            for member in structural["by_member"][:-1]:
                with TextIOWrapper(source.open(member["member"]), encoding="utf-8-sig", newline="") as stream:
                    reader = csv.reader(stream, strict=True)
                    header = next(reader)
                    if not set(COLUMNS).issubset(header) or len(set(header)) != len(header):
                        raise ValueError("Invalid CSV header")
                    if original_header is None:
                        original_header = header
                        writer.writerow(header)
                    if header != original_header:
                        raise ValueError("Source members have different schemas")
                    date_index = header.index("ordered_on")
                    raw_count = 0
                    for row in reader:
                        raw_count += 1
                        if len(row) != len(header):
                            raise ValueError("Malformed CSV row")
                        day = row[date_index].strip()
                        if date.fromisoformat(day).isoformat() != day or not day.startswith("2025-"):
                            raise ValueError("Unexpected or malformed supplier order date")
                        month = day[:7]
                        if month in kept:
                            kept[month] += 1
                            writer.writerow(row)
                        else:
                            discarded += 1
                    if raw_count != member["raw_rows"]:
                        raise ValueError(f"Documented member row count differs: {member['member']}")
                    checked.append({"member": member["member"], "raw_rows": raw_count})
    if not all(kept.values()) or sum(kept.values()) + discarded != structural["publisher_rows"]:
        raise ValueError("Incomplete January–August window or inconsistent row count")
    gross, quality, identities = normalized(destination, 2025)
    if (quality["export_rows"] != sum(kept.values()) or sorted(gross.month.unique()) != MONTHS
            or quality["missing_numeric_rows"] or len(np.unique(identities)) != len(identities)):
        raise ValueError("The eight-month slice failed integrity checks")
    if digest(raw) != structural["archive_sha256"]:
        raise ValueError("The quarantined source changed during filtering")
    write_json(run / "archive-audit.json", {"classification": CLASSIFICATION,
        "audited_at_utc": datetime.now(UTC).isoformat(), "evaluation_seal_sha256": digest(protocol_path),
        "source_sha256": structural["archive_sha256"], "slice_sha256": digest(destination),
        "checked_members": checked, "excluded_repeat_member": structural["by_member"][-1],
        "quarantined_sep_dec_rows_after_member_exclusion": discarded, "raw_rows_by_month": kept,
        "raw_rows": quality["export_rows"], "distinct_invoice_ids": len(identities),
        "exact_invoice_duplicates": quality["identical_duplicate_invoice_lines"],
        "conflicting_invoice_ids": 0, "missing_invoice_ids": 0, "missing_numeric_rows": 0,
        "gross_positive_rows": quality["gross_positive_lines"]})


def historical(out):
    evidence = {"2018_original": EARLY / "test-scores.json", "2024_original": LATE / "test-scores.json",
                "2024_phase_five": out / "scores-2024.json"}
    contextual = {}
    for label, path in evidence.items():
        archived = read_json(path)
        target = archived.get("months", archived.get("target_months"))[:8]
        if [month[-2:] for month in target] != [month[-2:] for month in MONTHS]:
            raise ValueError(f"Comparable calendar months are absent in {label}")
        def paired(scope):
            original = archived["scopes"][scope]
            if label != "2024_phase_five":
                return original["selected_60_month_method"], original["seasonal_naive"]
            methods = original["primary"]["arms"]
            return methods[archived["selected_on_development"][scope]], methods[BASELINE]
        company = paired("company")[0]["pooled_prefix"]["8"]["actual_usd"]
        contextual[label] = {"months": target, "scopes": {}}
        for scope in SCOPES:
            model, baseline = paired(scope)
            contextual[label]["scopes"][scope] = {
                "model": {field: {str(h): model[field][str(h)] for h in range(1, 9)}
                          for field in ("step", "pooled_prefix", "entity_cumulative")},
                "seasonal_naive": {field: {str(h): baseline[field][str(h)] for h in range(1, 9)}
                                   for field in ("step", "pooled_prefix", "entity_cumulative")},
                "coverage_percent_of_company": 100 * model["pooled_prefix"]["8"]["actual_usd"] / company,
            }
    return contextual


def score_intervals(out, run, table, frozen):
    with np.load(run / "intervals-2025-jan-aug.npz", allow_pickle=False) as bounds, np.load(
        out / "intervals-2024.npz", allow_pickle=False,
    ) as previous:
        old_table = pd.read_csv(out / "training-2024-monthly.csv", dtype={"entity": str, "month": str})
        old_months = [month.replace("2025", "2024") for month in MONTHS]
        result = {}
        for scope in SCOPES:
            ids = frozen[scope]["primary"][0]
            if not np.array_equal(ids, bounds[f"{scope}.ids"]):
                raise ValueError(f"Interval and point IDs differ for {scope}")
            actual = matrix(table, scope, "cents", MONTHS).reindex(columns=ids, fill_value=0).to_numpy() / 100
            old_ids = previous[f"{scope}.ids"]
            old_actual = matrix(old_table, scope, "cents", old_months).reindex(columns=old_ids, fill_value=0).to_numpy() / 100
            result[scope] = {}
            for prob in PROBABILITIES:
                low, high = bounds[f"{scope}.{prob}.lower"], bounds[f"{scope}.{prob}.upper"]
                prior_low, prior_high = previous[f"{scope}.{prob}.lower"][:8], previous[f"{scope}.{prob}.upper"][:8]
                result[scope][str(prob)] = {"2025": interval_metrics(actual, low, high),
                    "2024": interval_metrics(old_actual, prior_low, prior_high),
                    "pooled_prefix_2025": {h: interval_metrics(actual[:h], low[:h], high[:h]) for h in range(1, 9)}}
    return result


def evaluate(out, raw, run):
    lock, _, protocol_path = validate(out, raw, run)
    if (run / "opening.json").exists() or (run / "scores.json").exists():
        raise FileExistsError("The eight-month evaluation has already been opened")
    verified = read_json(run / "archive-audit.json")
    source = run / "iowa-2025-jan-aug.zip"
    if (verified["classification"] != CLASSIFICATION or verified["evaluation_seal_sha256"] != digest(protocol_path)
            or verified["slice_sha256"] != digest(source)):
        raise ValueError("The structural receipt is for a different partial test")
    gross, quality, _ = normalized(source, 2025)
    if quality["export_rows"] != verified["raw_rows"] or sorted(gross.month.unique()) != MONTHS:
        raise ValueError("January–August slice differs from its structural receipt")
    all_forecasts = load_forecasts(out / "forecasts-2025.npz")
    forecast_set = {scope: {cohort: (ids, {arm: point[:8] for arm, point in predictions.items()})
                           for cohort, (ids, predictions) in cohorts.items()}
                    for scope, cohorts in all_forecasts.items()}
    table = aggregate(gross)
    write_json(run / "opening.json", {"classification": CLASSIFICATION,
        "opened_at_utc": datetime.now(UTC).isoformat(), "months": MONTHS,
        "evaluation_seal_sha256": digest(protocol_path), "archive_audit_sha256": digest(run / "archive-audit.json"),
        "forecast_seal_sha256": digest(out / "seal-2025.json")})
    scopes = score_fold(table, MONTHS, forecast_set, read_json(CONTRACT))
    write_json(run / "scores.json", {"classification": CLASSIFICATION, "months": MONTHS, "scopes": scopes,
        "selected_on_development": lock["selected_on_development"], "quality": quality,
        "historical_first_eight_months": historical(out), "intervals": score_intervals(out, run, table, all_forecasts)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "audit", "evaluate"))
    parser.add_argument("directory", type=Path)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    out = args.directory.resolve()
    {"prepare": prepare, "audit": audit, "evaluate": evaluate}[args.action](out, args.source.resolve(), out / "holdouts/2025-jan-aug")


if __name__ == "__main__":
    main()
