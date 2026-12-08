"""Prepare a GBP revenue evaluation plan without opening holdout sales values."""

import argparse
import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

from app.backtest_cohort import freeze_cohort
from app.experiment_v2 import latest_fiscal_end, readiness
from app.model_series import indexed_month, load_snapshot, month_index
from app.pooled_experiment import SEALED_XGBOOST

SCOPES = ("company", "country", "product", "customer")


def window_end(complete, mode):
    indices = {month_index(month) for month in complete}
    if len(indices) < 36:
        raise ValueError("At least 36 consecutive complete months are required")
    end = latest_fiscal_end(indices) if mode == "fixed_origin" else max(indices)
    if end is None or not set(range(end - 35, end + 1)) <= indices:
        raise ValueError("The selected test boundary requires 36 consecutive complete months")
    return end


def make_plan(template, snapshot, profile, profile_hash, source_id, attestation):
    experiment = deepcopy(template)
    if (experiment["target"], experiment["unit"]) != ("revenue", "GBP"):
        raise ValueError("Expected a GBP revenue template")
    if experiment["scope"] not in SCOPES or experiment["scope"] not in snapshot.series:
        raise ValueError("Expected a scope supported by the sales snapshot")
    complete = sorted(snapshot.complete)
    end = window_end(complete, experiment["mode"])
    start = end
    covered = set(complete)
    while start > 12 and indexed_month(start - 1) in covered:
        start -= 1
    cutoff = indexed_month(end - 24)
    experiment["windows"] = {
        "train": {"start": indexed_month(start), "end": cutoff},
        "validation": {"start": indexed_month(end - 23), "end": indexed_month(end - 12)},
        "test": {"start": indexed_month(end - 11), "end": indexed_month(end)},
    }
    origin_count = 12 if experiment["mode"] == "rolling_origin" else 1
    experiment["origins"] = {
        name: [indexed_month(origin) for origin in range(first, first + origin_count)]
        for name, first in (("validation", end - 24), ("test", end - 12))
    }
    experiment["data"] = {
        "source_id": source_id,
        "canonical_sha256": profile["canonical_sha256"],
        "profile_sha256": profile_hash,
        "complete_months": complete,
        "partial_months": sorted(snapshot.partial),
        "test_unseen_attestation": attestation,
    }
    experiment["cohort"]["cutoff"] = cutoff
    manifest, identity, _ = freeze_cohort(snapshot, experiment)
    if not manifest["entities"]:
        raise ValueError(f"No eligible {experiment['scope']} series at the development cutoff")
    experiment["cohort"]["sha256"] = identity
    return experiment


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("csv", "profile", "templates", "registry", "output"):
        parser.add_argument(argument, type=Path)
    parser.add_argument("--mode", choices=("fixed_origin", "rolling_origin"), required=True)
    parser.add_argument("--scope", choices=SCOPES, default="product")
    parser.add_argument("--acceptance-policy", type=Path)
    parser.add_argument(
        "--xgboost", action="store_true", help="Register the two frozen XGBoost candidates"
    )
    parser.add_argument("--source-id", required=True, help="Stable dataset lineage identifier")
    parser.add_argument(
        "--attestation", required=True, help="Reference to the unseen-period evidence"
    )
    args = parser.parse_args()
    profile_bytes = args.profile.read_bytes()
    profile = json.loads(profile_bytes.decode("utf-8-sig"))
    if profile.get("policy_version") != "positive-sales-gbp-v1" or (
        profile.get("currency", "GBP") != "GBP"
    ):
        raise ValueError("Profile must attest the GBP positive-sales policy")
    complete = sorted(profile["coverage"]["complete_months"])
    cutoff = indexed_month(window_end(complete, args.mode) - 24)
    snapshot = load_snapshot(args.csv, args.profile, through=cutoff)
    templates = json.loads(args.templates.read_bytes())["experiments"]
    matches = [
        item for item in templates if item["mode"] == args.mode and item["scope"] == args.scope
    ]
    if matches:
        (template,) = matches
    else:
        (template,) = [
            item for item in templates if item["mode"] == args.mode and item["scope"] == "product"
        ]
        template = {
            **template,
            "scope": args.scope,
            "experiment_id": f"{template['experiment_id']}-{args.scope}",
        }
        if args.acceptance_policy is None:
            parser.error(
                "--acceptance-policy is required when adapting a template to another scope"
            )
    if args.acceptance_policy:
        template = {**template, "acceptance": json.loads(args.acceptance_policy.read_bytes())}
    if args.xgboost:
        candidates = list(dict.fromkeys([*template["candidates"], *SEALED_XGBOOST]))
        template = {
            **template,
            "candidates": candidates,
            "candidate_budget": len(candidates),
            "feature_version": "baselines-xgboost-v2.1",
        }
    experiment = make_plan(
        template,
        snapshot,
        profile,
        sha256(profile_bytes).hexdigest(),
        args.source_id,
        args.attestation,
    )
    registry = json.loads(args.registry.read_bytes())
    blockers = readiness(experiment, registry)
    if blockers:
        raise ValueError("Cannot prepare plan: " + ", ".join(blockers))
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(experiment, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
