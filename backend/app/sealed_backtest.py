# Araştırma değerlendirmesi. Önceden belirlenmiş veri kesitlerinde adayları geçmişe dönük sınar.
"""Run sealed annual and monthly baseline research on an attested v2 snapshot."""

import argparse
import hashlib
import json
from collections import defaultdict
from dataclasses import replace
from importlib.util import find_spec
from math import fsum
from pathlib import Path

from app.backtest import fixed_origin_rows
from app.backtest_cohort import cold_start_report, freeze_cohort
from app.backtest_diagnostics import training_segments
from app.backtest_intervals import evaluate_intervals
from app.baselines import future_months
from app.experiment_v2 import readiness, seal_selection, verify_selection, write_selection
from app.forecast_metrics import compare
from app.forecast_promotion import CANDIDATES, predict_candidates
from app.model_series import load_snapshot
from app.pooled_experiment import SEALED_XGBOOST, sealed_predictions


def verify_candidate_support(experiment):
    candidates = set(experiment["candidates"])
    advanced = candidates & SEALED_XGBOOST.keys()
    if experiment["target"] != "revenue" or not candidates <= {*CANDIDATES, *SEALED_XGBOOST}:
        raise ValueError("This runner supports the registered GBP revenue methods")
    expected_version = "baselines-xgboost-v2.1" if advanced else "baselines-v2.1"
    if experiment["feature_version"] != expected_version:
        raise ValueError("Feature version does not match the experiment candidates")
    if advanced and find_spec("xgboost") is None:
        raise ValueError(
            "Install the forecasting extra before evaluating sealed XGBoost candidates"
        )


def _verified_snapshot(experiment, csv, profile, *, through):
    verify_candidate_support(experiment)
    data = experiment["data"]
    profile_bytes = profile.read_bytes()
    if hashlib.sha256(profile_bytes).hexdigest() != data["profile_sha256"]:
        raise ValueError("Profile hash differs from experiment")
    if (
        json.loads(profile_bytes.decode("utf-8-sig"))["canonical_sha256"]
        != data["canonical_sha256"]
    ):
        raise ValueError("Canonical hash differs from experiment")
    snapshot = load_snapshot(csv, profile, through=through)
    if snapshot.complete != set(data["complete_months"]) or snapshot.partial != set(
        data["partial_months"]
    ):
        raise ValueError("Snapshot coverage differs from protocol")
    manifest, identity, _ = freeze_cohort(snapshot, experiment)
    if identity != experiment["cohort"]["sha256"] or not manifest["entities"]:
        raise ValueError("Frozen cohort differs from protocol or is empty")
    return snapshot, manifest


def _rows(snapshot, manifest, experiment, partition, methods):
    rows = {method: [] for method in methods}

    def predict(training, horizon):
        predictions = predict_candidates(training, horizon)
        return {method: predictions[method] for method in methods if method in predictions}

    def predict_pooled(training, months):
        return sealed_predictions(training, months, methods, experiment["seed"])

    for origin in experiment["origins"][partition]:
        months = future_months(origin, experiment["horizon"])
        fold = fixed_origin_rows(
            snapshot,
            experiment["scope"],
            manifest["entities"],
            {"start": experiment["windows"]["train"]["start"], "end": origin},
            {"start": months[0], "end": months[-1], "horizon": len(months)},
            predict,
            experiment_id=experiment["experiment_id"],
            pooled_predict=predict_pooled
            if any(method in SEALED_XGBOOST for method in methods)
            else None,
        )
        # Metrics group partitions while each observation retains its own origin.
        for method, observations in fold.items():
            rows[method].extend(replace(row, fold=partition) for row in observations)
    return rows


def _score(snapshot, manifest, experiment, partition, methods, *, selected=None):
    period = experiment["windows"][partition]
    rows = _rows(snapshot, manifest, experiment, partition, methods)
    incumbent = experiment["incumbent"]
    result = {
        "comparison": {method: compare(rows[incumbent], values) for method, values in rows.items()},
        "coverage": cold_start_report(snapshot, manifest, period["start"], period["end"]),
    }
    if experiment["horizon"] == 12:
        ranges = {"1": (1, 1), "1-3": (1, 3), "1-6": (1, 6), "7-12": (7, 12), "1-12": (1, 12)}
        result["horizon_comparison"] = {
            label: {
                method: compare(
                    (row for row in rows[incumbent] if first <= row.horizon <= last),
                    (row for row in values if first <= row.horizon <= last),
                )
                for method, values in rows.items()
            }
            for label, (first, last) in ranges.items()
        }
    if partition == "test":
        _, bands = training_segments(
            snapshot, experiment["scope"], manifest["entities"], experiment["windows"]["train"]
        )
        segment_entities = {
            "high_volume": {entity for entity, band in bands.items() if band["volume"] == "upper"},
            "sparse": {entity for entity, band in bands.items() if band["zero_share"] == "upper"},
        }
        calibration = _rows(snapshot, manifest, experiment, "validation", (selected,))
        result["intervals"] = evaluate_intervals([calibration[selected]], rows[selected])
        result["largest_errors_by_month"] = _error_months(rows[selected])
        result["critical_segments"] = (
            {
                segment: compare(
                    (row for row in rows[incumbent] if row.entity in members),
                    (row for row in rows[selected] if row.entity in members),
                )
                if members
                else None
                for segment, members in segment_entities.items()
            }
            if experiment["scope"] != "company"
            else {}
        )
    return result


def _error_months(rows):
    grouped = defaultdict(float)
    for row in rows:
        grouped[row.target_month] += abs(row.actual - row.prediction)
    total = fsum(grouped.values())
    return [
        {
            "month": month,
            "absolute_error": error,
            "share_percent": 100 * error / total if total else None,
        }
        for month, error in sorted(grouped.items(), key=lambda item: (-item[1], item[0]))
    ]


def _checks(comparison, policy):
    score = comparison["candidate"]
    gain = comparison["relative_mae_improvement"]
    wape, bias = score["wape_percent"], score["bias_percent"]
    return {
        "mae": gain is not None and gain >= policy["minimum_relative_mae_improvement"],
        "rmse": comparison["rmse_no_worse"],
        "wape": wape is not None and wape <= policy["max_wape_percent"],
        "bias": bias is not None and abs(bias) <= policy["max_absolute_bias_percent"],
    }


def _write(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")


def claim_test_period(ledger, experiment, selection_sha256):
    """Reject overlapping test windows for the same source in the shared ledger."""
    source = experiment["data"]["source_id"]
    source_key = hashlib.sha256(source.encode()).hexdigest()
    source_ledger = ledger / source_key
    source_ledger.mkdir(parents=True, exist_ok=True)
    lock = source_ledger / ".claim-lock"
    lock.mkdir()
    try:
        period = experiment["windows"]["test"]
        for entry in source_ledger.glob("*.json"):
            existing = json.loads(entry.read_bytes())
            if period["start"] <= existing["end"] and existing["start"] <= period["end"]:
                raise FileExistsError("Test period overlaps a previous claim for this source")
        _write(
            source_ledger / f"{selection_sha256}.json",
            {
                **period,
                "source_id": source,
                "selection_sha256": selection_sha256,
                "experiment_id": experiment["experiment_id"],
            },
        )
    finally:
        lock.rmdir()


def read_json(path):
    return json.loads(path.read_bytes())


def verified_test(experiment, registry, directory, provenance):
    blockers = readiness(experiment, registry)
    if blockers:
        raise ValueError("Experiment is blocked: " + ", ".join(blockers))
    verify_candidate_support(experiment)
    seal = read_json(directory / "selection.json")
    verify_selection(seal, experiment, registry)
    payload = seal["payload"]
    if payload["provenance"] != provenance:
        raise ValueError("Code, working tree or dependency provenance differs from selection")
    validation_hash = hashlib.sha256((directory / "validation.json").read_bytes()).hexdigest()
    if payload["validation_sha256"] != validation_hash:
        raise ValueError("Validation artifact changed after selection")
    if payload["fitted_parameters"]:
        raise ValueError("This baseline runner cannot apply learned parameters")
    for name in ("test-receipt.json", "test.json", "test-result-receipt.json"):
        if (directory / name).exists():
            raise FileExistsError(f"Test artifact already exists: {directory / name}")
    return seal


def score_verified_test(experiment, seal, csv, profile, directory):
    selected = seal["payload"]["selected"]
    methods = tuple(dict.fromkeys((experiment["reference"], experiment["incumbent"], selected)))
    snapshot, manifest = _verified_snapshot(
        experiment, csv, profile, through=experiment["windows"]["test"]["end"]
    )
    report = _score(snapshot, manifest, experiment, "test", methods, selected=selected)
    policy = experiment["acceptance"]
    checks = _checks(report["comparison"][selected], policy)
    for name, segment in report["critical_segments"].items():
        improvement = segment["relative_mae_improvement"] if segment else None
        checks[name] = improvement is not None and (
            -improvement <= policy["segment_max_relative_mae_degradation"][name]
        )
    report["selection_sha256"] = seal["sha256"]
    report["checks"] = checks
    report["promotion"] = (
        "blocked_pending_release_review" if all(checks.values()) else "blocked_by_metrics"
    )
    result_path = directory / "test.json"
    _write(result_path, report)
    _write(
        directory / "test-result-receipt.json",
        {
            "selection_sha256": seal["sha256"],
            "report_sha256": hashlib.sha256(result_path.read_bytes()).hexdigest(),
        },
    )


def run_test_batch(experiments, registry, csv, profile, directory, provenance, ledger):
    scopes = {"company", "country", "product", "customer"}
    if len(experiments) != len(scopes) or {e["scope"] for e in experiments} != scopes:
        raise ValueError("Expected one experiment for each of the four forecast scopes")
    first = experiments[0]
    if any(
        (e["mode"], e["horizon"], e["unit"], e["target"]) != ("fixed_origin", 12, "GBP", "revenue")
        or any(e[key] != first[key] for key in ("data", "windows", "origins"))
        for e in experiments
    ):
        raise ValueError("Annual batch requires matching sales sources, cutoffs and test windows")
    runs = [directory / e["scope"] for e in experiments]
    seals = [
        verified_test(e, registry, run, provenance)
        for e, run in zip(experiments, runs, strict=True)
    ]
    batch_hash = hashlib.sha256(
        "".join(sorted(seal["sha256"] for seal in seals)).encode()
    ).hexdigest()
    # Check every selection before opening any actuals, then claim the shared test window once.
    claim_test_period(ledger, first, batch_hash)
    for experiment, run, seal in zip(experiments, runs, seals, strict=True):
        _write(
            run / "test-receipt.json",
            {
                "experiment_id": experiment["experiment_id"],
                "seal": seal["sha256"],
                "batch": batch_hash,
            },
        )
    for experiment, run, seal in zip(experiments, runs, seals, strict=True):
        score_verified_test(experiment, seal, csv, profile, run)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("select", "test", "test-batch"))
    for name in ("experiment", "registry", "csv", "profile", "directory", "provenance"):
        parser.add_argument(name, type=Path)
    parser.add_argument(
        "--ledger",
        type=Path,
        default=Path("artifacts/evaluations/v2/.test-ledger"),
        help="Shared test-claim directory for all experiments on this host",
    )
    args = parser.parse_args()

    experiment, registry = read_json(args.experiment), read_json(args.registry)
    provenance = read_json(args.provenance)
    if args.stage == "test-batch":
        run_test_batch(
            experiment["experiments"],
            registry,
            args.csv,
            args.profile,
            args.directory,
            provenance,
            args.ledger,
        )
        return
    blockers = readiness(experiment, registry)
    if blockers:
        raise ValueError("Experiment is blocked: " + ", ".join(blockers))
    validation = args.directory / "validation.json"
    selection = args.directory / "selection.json"
    if args.stage == "test":
        seal = verified_test(experiment, registry, args.directory, provenance)
        claim_test_period(args.ledger, experiment, seal["sha256"])
        _write(
            args.directory / "test-receipt.json",
            {"experiment_id": experiment["experiment_id"], "seal": seal["sha256"]},
        )
        score_verified_test(experiment, seal, args.csv, args.profile, args.directory)
        return

    args.directory.mkdir(parents=True)
    methods = experiment["candidates"]
    snapshot, manifest = _verified_snapshot(
        experiment, args.csv, args.profile, through=experiment["windows"]["validation"]["end"]
    )
    report = _score(snapshot, manifest, experiment, "validation", methods)
    incumbent = experiment["incumbent"]
    report["checks"] = {
        method: _checks(score, experiment["acceptance"])
        for method, score in report["comparison"].items()
    }
    winner = min(
        (name for name in methods if name != incumbent and all(report["checks"][name].values())),
        key=lambda name: (report["comparison"][name]["candidate"]["mae"], name),
        default=incumbent,
    )
    _write(validation, report)
    write_selection(
        selection,
        seal_selection(
            experiment,
            registry,
            selected=winner,
            fitted_parameters={},
            validation_sha256=hashlib.sha256(validation.read_bytes()).hexdigest(),
            provenance=provenance,
        ),
    )


if __name__ == "__main__":
    main()
