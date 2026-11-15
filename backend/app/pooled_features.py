"""Build cutoff-locked pooled revenue features without reading scoring targets."""

import argparse
import csv
import hashlib
import io
import json
import math
import os
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from tempfile import TemporaryDirectory

from app.model_series import Snapshot, covered_series, lag_windows, load_snapshot, month_index


@dataclass(frozen=True)
class FeatureRow:
    entity_code: int
    target_month: str
    actual_units: int
    lag_1_units: int
    lag_2_units: int
    lag_3_units: int
    previous_three_mean_units: float
    month_sin: float
    month_cos: float


@dataclass(frozen=True)
class PooledFeatures:
    scope: str
    target: str
    fit_start: str
    cutoff: str
    eligible_entities: tuple[str, ...]
    fitted_codes: dict[str, int]
    rows: tuple[FeatureRow, ...]
    candidate: bool


def prepare_pooled_features(snapshot: Snapshot, experiment: dict, scope: str) -> PooledFeatures:
    pooled = experiment["pooled_xgboost"]
    if scope not in pooled["scopes"] or experiment["target"] != "revenue":
        raise ValueError("Expected a configured pooled scope for revenue")
    eligibility = experiment["eligibility"]
    start = experiment["development_fit"]["start"]
    cutoff = eligibility["cohort_cutoff"]
    if cutoff != experiment["development_fit"]["end"]:
        raise ValueError("Cohort cutoff must match the development fit boundary")

    cohort = []
    codes = {}
    rows = []
    for entity, observations in sorted(snapshot.series[scope].items()):
        series = covered_series(observations, snapshot.complete, start, cutoff)
        if (
            len(series) < eligibility["covered_months"]
            or sum(value > 0 for value in series.values()) < eligibility["nonzero_months"]
        ):
            continue
        cohort.append(entity)
        windows = list(lag_windows(series))
        if not windows:
            continue
        code = len(codes)
        codes[entity] = code
        for month, actual, previous in windows:
            lag_1, lag_2, lag_3 = previous
            angle = (month_index(month) % 12) * math.tau / 12
            rows.append(
                FeatureRow(
                    code,
                    month,
                    actual,
                    lag_1,
                    lag_2,
                    lag_3,
                    sum(previous) / 3,
                    math.sin(angle),
                    math.cos(angle),
                )
            )
    candidate = (
        len(cohort) >= pooled["minimum_entities"] and len(rows) >= pooled["minimum_feature_rows"]
    )
    return PooledFeatures(
        scope, "revenue", start, cutoff, tuple(cohort), codes, tuple(rows), candidate
    )


def _write_frozen(path: Path, content: bytes) -> None:
    with TemporaryDirectory(dir=path.parent) as temporary:
        staged = Path(temporary) / path.name
        staged.write_bytes(content)
        try:
            if os.name == "nt":
                staged.rename(path)
            else:
                path.hardlink_to(staged)
        except FileExistsError:
            if path.read_bytes() != content:
                raise ValueError("Frozen experiment output differs. Use a new directory.") from None


def save_pooled_features(features: PooledFeatures, root: Path, canonical_sha256: str):
    root.mkdir(parents=True, exist_ok=True)
    prefix = f"{features.scope}-{features.target}"
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(
        stream, [field.name for field in fields(FeatureRow)], lineterminator="\n"
    )
    writer.writeheader()
    writer.writerows(asdict(row) for row in features.rows)
    feature_bytes = stream.getvalue().encode("utf-8")
    manifest = {
        "schema_version": 1,
        "scope": features.scope,
        "target": features.target,
        "canonical_sha256": canonical_sha256,
        "features_sha256": hashlib.sha256(feature_bytes).hexdigest(),
        "fit_start": features.fit_start,
        "cutoff": features.cutoff,
        "eligible_entities": features.eligible_entities,
        "fitted_codes": features.fitted_codes,
        "unknown_entity_policy": "reject_unseen_entity",
        "feature_rows": len(features.rows),
        "advanced_candidate": features.candidate,
    }
    manifest_bytes = (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    _write_frozen(root / f"{prefix}.cohort.json", manifest_bytes)
    _write_frozen(root / f"{prefix}.features.csv", feature_bytes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("profile", type=Path)
    parser.add_argument("experiment", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    experiment = json.loads(args.experiment.read_text(encoding="utf-8-sig"))
    profile = json.loads(args.profile.read_text(encoding="utf-8-sig"))
    snapshot = load_snapshot(args.csv, args.profile)
    for scope in experiment["pooled_xgboost"]["scopes"]:
        features = prepare_pooled_features(snapshot, experiment, scope)
        save_pooled_features(features, args.output, profile["canonical_sha256"])
        print(
            f"{scope}: {len(features.fitted_codes)} fitted entities, "
            f"{len(features.rows)} feature rows"
        )


if __name__ == "__main__":
    main()
