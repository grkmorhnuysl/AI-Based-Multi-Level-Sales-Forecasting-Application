"""Offline v2 protocol checks and selection seals; never publishes a model."""

import argparse
import hashlib
import json
import math
import re
from pathlib import Path

METRICS = {
    "mae",
    "rmse",
    "wape_percent",
    "bias_percent",
    "by_entity",
    "by_horizon",
    "origin_totals",
    "coverage",
}


def digest(value):
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def month(value):
    require(
        isinstance(value, str) and re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", value),
        "Expected YYYY-MM",
    )
    year, number = map(int, value.split("-"))
    require(year > 0, "Expected positive year")
    return year * 12 + number - 1


def window(value):
    start, end = month(value["start"]), month(value["end"])
    require(start <= end, "Reversed window")
    return set(range(start, end + 1))


def number(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def latest_fiscal_end(complete):
    """Return the latest November ending a fully covered December–November year."""
    return max(
        (end for end in complete if end % 12 == 10 and set(range(end - 11, end + 1)) <= complete),
        default=None,
    )


def readiness(experiment, seen_registry):
    """Reject malformed plans; return reasons a valid draft cannot open a test.

    Missing data/decisions are allowed in a draft, never in a sealed selection.
    Source identifiers denote dataset lineage, not a particular file hash.
    """
    e = experiment
    require(isinstance(e["experiment_id"], str) and bool(e["experiment_id"]), "Missing ID")
    require(
        (e["target"], e["unit"]) in {("revenue", "GBP"), ("quantity", "units")},
        "Target/unit mismatch",
    )
    require(e["scope"] in {"company", "country", "product", "customer"}, "Invalid scope")
    require(
        (e["mode"], e["horizon"]) in {("fixed_origin", 12), ("rolling_origin", 1)}
        and type(e["horizon"]) is int,
        "Mode/horizon mismatch",
    )
    candidates = e["candidates"]
    require(
        isinstance(candidates, list)
        and bool(candidates)
        and all(isinstance(c, str) and c for c in candidates),
        "Invalid candidates",
    )
    require(len(set(candidates)) == len(candidates), "Duplicate candidates")
    require(
        type(e["candidate_budget"]) is int and 0 < len(candidates) <= e["candidate_budget"],
        "Candidate budget exceeded",
    )
    require(
        e["reference"] == "seasonal_naive"
        and e["reference"] in candidates
        and e["incumbent"] in candidates,
        "Missing reference/incumbent",
    )
    require(set(e["metrics"]) == METRICS, "Required metrics differ")
    require(
        isinstance(e["feature_version"], str) and bool(e["feature_version"]),
        "Missing feature version",
    )
    require(type(e["seed"]) is int, "Seed must be an integer")
    cohort = e["cohort"]
    require(
        cohort["freeze"] is True and cohort["cold_start"] == "separate_report",
        "Frozen cohort and cold-start report required",
    )
    require(
        type(cohort["minimum_complete_months"]) is int
        and type(cohort["minimum_nonzero_months"]) is int
        and 0 < cohort["minimum_nonzero_months"] <= cohort["minimum_complete_months"]
        and cohort["minimum_complete_months"] >= 12,
        "Invalid cohort eligibility",
    )
    policy = e["acceptance"]
    require(
        policy["selection_partition"] == "validation"
        and policy["require_rmse_no_worse"] is True
        and policy["zero_reference_mae"] == "block_promotion",
        "Unsafe selection policy",
    )
    require(
        number(policy["minimum_relative_mae_improvement"])
        and 0.05 <= policy["minimum_relative_mae_improvement"] <= 1,
        "Minimum relative improvement must be at least 5%",
    )
    require(
        number(policy["stretch_relative_mae_improvement"])
        and policy["minimum_relative_mae_improvement"]
        <= policy["stretch_relative_mae_improvement"]
        <= 1,
        "Invalid stretch target",
    )
    segments = policy["segment_max_relative_mae_degradation"]
    require(set(segments) == {"high_volume", "sparse"}, "Required critical segments differ")
    thresholds = [
        policy["max_wape_percent"],
        policy["max_absolute_bias_percent"],
        *segments.values(),
    ]
    require(all(v is None or number(v) for v in thresholds), "Invalid business threshold")
    for label, value in (
        ("business_decision", policy["business_decision"]),
        ("source_id", e["data"]["source_id"]),
        ("test_unseen_attestation", e["data"]["test_unseen_attestation"]),
    ):
        require(
            value is None or (isinstance(value, str) and bool(value.strip())), f"Invalid {label}"
        )
    blockers = []
    if any(v is None for v in thresholds) or not policy["business_decision"]:
        blockers.append("missing_business_thresholds_or_decision")
    data = e["data"]
    for field in ("canonical_sha256", "profile_sha256"):
        require(data[field] is None or sha256(data[field]), f"Invalid {field}")
    if not data["source_id"] or not data["canonical_sha256"] or not data["profile_sha256"]:
        blockers.append("missing_data_identity")
    complete_list = [month(m) for m in data["complete_months"]]
    partial_list = [month(m) for m in data["partial_months"]]
    complete, partial = set(complete_list), set(partial_list)
    require(
        len(complete) == len(complete_list) and len(partial) == len(partial_list),
        "Duplicate coverage month",
    )
    require(not complete & partial, "Month cannot be both complete and partial")
    require(cohort["sha256"] is None or sha256(cohort["sha256"]), "Invalid cohort hash")
    if not cohort["sha256"]:
        blockers.append("missing_cohort_hash")
    require(seen_registry["version"] == "2", "Invalid seen-period registry")
    seen = set()
    for record in seen_registry["periods"]:
        months = window(record)
        if record["source_id"] == data["source_id"]:
            seen.update(months)
    if not data["test_unseen_attestation"]:
        blockers.append("missing_unseen_test_attestation")
    windows = e["windows"]
    require(set(windows) == {"train", "validation", "test"}, "Invalid partitions")
    if any(v is None for v in windows.values()):
        blockers.append("missing_windows")
        return blockers
    spans = {name: window(value) for name, value in windows.items()}
    train, validation, test = (spans[name] for name in ("train", "validation", "test"))
    require(
        len(train) >= cohort["minimum_complete_months"] and len(validation) == len(test) == 12,
        "Require at least 12+12+12 months",
    )
    require(
        max(train) + 1 == min(validation) and max(validation) + 1 == min(test),
        "Partitions must be consecutive and disjoint",
    )
    if not (train | validation | test) <= complete:
        blockers.append("incomplete_month_coverage")
    require(
        cohort["cutoff"] is not None and month(cohort["cutoff"]) == max(train),
        "Cohort cutoff must equal development cutoff",
    )
    require(set(e["origins"]) == {"validation", "test"}, "Invalid origin partitions")
    for partition in ("validation", "test"):
        scoring = spans[partition]
        expected = (
            [min(scoring) - 1] if e["mode"] == "fixed_origin" else [m - 1 for m in sorted(scoring)]
        )
        require(
            [month(m) for m in e["origins"][partition]] == expected, f"Invalid {partition} origins"
        )
    if test & seen:
        blockers.append("test_period_already_seen")
    if e["mode"] == "fixed_origin":
        require(min(test) % 12 == 11, "Annual test must start in December")
        if max(test) != latest_fiscal_end(complete):
            blockers.append("test_is_not_latest_complete_fiscal_year")
    elif complete and max(test) != max(complete):
        blockers.append("test_is_not_latest_twelve_complete_months")
    return blockers


def validate_bundle(bundle, registry):
    require(bundle["version"] == "2", "Expected experiment version 2")
    require(bundle["status"] in {"draft", "locked"}, "Invalid bundle status")
    experiments = bundle["experiments"]
    require(bool(experiments), "Empty experiment bundle")
    ids = [e["experiment_id"] for e in experiments]
    require(len(set(ids)) == len(ids), "Experiment IDs must be unique")
    result = {e["experiment_id"]: readiness(e, registry) for e in experiments}
    require(
        bundle["status"] != "locked" or not any(result.values()),
        "Locked bundle has unresolved blockers",
    )
    return result


def seal_selection(
    experiment, registry, *, selected, fitted_parameters, validation_sha256, provenance
):
    """Freeze validation choice and calibration before a separate test process.

    This hash proves integrity, not chronology or independent-data provenance.
    Test execution and one-use consumption are D07 responsibilities.
    """
    blockers = readiness(experiment, registry)
    require(not blockers, "Test blocked: " + ", ".join(blockers))
    require(selected in experiment["candidates"], "Selected method was not preregistered")
    require(sha256(validation_sha256), "Invalid validation hash")
    require(isinstance(fitted_parameters, dict), "Parameters must include calibration/weights")
    require(
        set(provenance) == {"code_commit", "working_tree_sha256", "dependency_lock_sha256"},
        "Incomplete code/dependency provenance",
    )
    require(
        isinstance(provenance["code_commit"], str)
        and re.fullmatch(r"[0-9a-f]{40}", provenance["code_commit"]),
        "Invalid commit",
    )
    require(
        all(sha256(provenance[k]) for k in ("working_tree_sha256", "dependency_lock_sha256")),
        "Invalid provenance hash",
    )
    payload = {
        "version": "2",
        "experiment_id": experiment["experiment_id"],
        "protocol_sha256": digest(experiment),
        "seen_registry_sha256": digest(registry),
        "selected": selected,
        "fitted_parameters": fitted_parameters,
        "validation_sha256": validation_sha256,
        "provenance": provenance,
    }
    # JSON round-trip detaches mutable caller data from the sealed payload.
    return json.loads(json.dumps({"payload": payload, "sha256": digest(payload)}, allow_nan=False))


def verify_selection(seal, experiment, registry):
    require(digest(seal["payload"]) == seal["sha256"], "Selection seal has changed")
    p = seal["payload"]
    require(
        p["version"] == "2" and p["experiment_id"] == experiment["experiment_id"],
        "Selection identity mismatch",
    )
    require(p["protocol_sha256"] == digest(experiment), "Protocol changed after selection")
    require(p["seen_registry_sha256"] == digest(registry), "Seen-period registry changed")
    expected = seal_selection(
        experiment,
        registry,
        selected=p["selected"],
        fitted_parameters=p["fitted_parameters"],
        validation_sha256=p["validation_sha256"],
        provenance=p["provenance"],
    )
    require(expected == seal, "Invalid selection seal")


def write_selection(path, seal):
    encoded = json.dumps(seal, indent=2, allow_nan=False) + "\n"
    with Path(path).open("x", encoding="utf-8") as stream:
        stream.write(encoded)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contract", type=Path)
    parser.add_argument("seen_registry", type=Path)
    args = parser.parse_args()
    try:
        blockers = validate_bundle(
            json.loads(args.contract.read_bytes()), json.loads(args.seen_registry.read_bytes())
        )
    except (ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    print(json.dumps({"test_readiness_blockers": blockers}, indent=2))
    raise SystemExit(2 if any(blockers.values()) else 0)


if __name__ == "__main__":
    main()
