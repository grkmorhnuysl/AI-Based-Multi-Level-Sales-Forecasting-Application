"""Run the frozen D04 historical comparison recipe on Online Retail II."""

import argparse
import hashlib
import json
from pathlib import Path
from time import perf_counter

from app.backtest_scope_candidates import compare_scope_candidates
from app.model_series import covered_series, load_snapshot
from app.simple_backtest import compare_later_fold

FIT = {"start": "2009-12", "end": "2010-11"}
VALIDATION = {"start": "2010-12", "end": "2011-05", "horizon": 6}
LATER = {
    "fit": {"start": "2009-12", "end": "2011-05"},
    "scoring": {"start": "2011-06", "end": "2011-11", "horizon": 6},
    "minimum_entities": 25,
    "calibration_method": "median_12",
}
EXPERIMENT = "online-retail-ii-d04-historical"
CANONICAL_HASH = "417bf65ca7dd5db6b53e7360de3ac6890a9c1aa8dddeb13e731fa698296c6deb"


def cohort(snapshot, scope, minimum, maximum=12):
    entities = []
    for entity, source in sorted(snapshot.series[scope].items()):
        history = covered_series(source, snapshot.complete, FIT["start"], FIT["end"])
        positive = sum(value > 0 for value in history.values())
        if len(history) == 12 and minimum <= positive <= maximum:
            entities.append(entity)
    return entities


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("csv", "profile", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    started = perf_counter()
    profile_bytes = args.profile.read_bytes()
    if json.loads(profile_bytes.decode("utf-8-sig"))["canonical_sha256"] != CANONICAL_HASH:
        raise ValueError("This recipe requires the known Online Retail II snapshot")
    snapshot = load_snapshot(args.csv, args.profile, through=LATER["scoring"]["end"])
    report = {
        "classification": "seen_historical_exploration",
        "canonical_sha256": CANONICAL_HASH,
        "profile_sha256": hashlib.sha256(profile_bytes).hexdigest(),
        "fit": FIT,
        "validation": VALIDATION,
        "check": LATER,
        "scope_candidates": {
            scope: compare_scope_candidates(
                snapshot,
                scope,
                cohort(snapshot, scope, *limits),
                LATER["fit"],
                LATER["scoring"],
                experiment_id=EXPERIMENT,
            )
            for scope, limits in {"company": (12,), "country": (10,), "product": (6, 8)}.items()
        },
        "policies": {
            scope: compare_later_fold(
                snapshot,
                scope,
                cohort(snapshot, scope, 6),
                FIT,
                VALIDATION,
                LATER,
                experiment_id=EXPERIMENT,
            )
            for scope in ("product", "customer")
        },
        "seconds": perf_counter() - started,
    }
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
