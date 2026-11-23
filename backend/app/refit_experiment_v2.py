"""Refit a successful sealed v2 experiment into a local experimental bundle."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import NAMESPACE_URL, uuid5

from app.backtest import complete_training_cohort
from app.backtest_cohort import freeze_cohort
from app.experiment_v2 import verify_selection
from app.experimental_artifact import build_artifact, decode_artifact
from app.sealed_backtest import _verified_snapshot


def refit_bundle(experiment, registry, seal, report, snapshot, destination):
    verify_selection(seal, experiment, registry)
    cohort, cohort_hash, _ = freeze_cohort(snapshot, experiment)
    if cohort_hash != experiment["cohort"]["sha256"] or not cohort["entities"]:
        raise ValueError("Refit cohort does not match the sealed experiment")
    start = experiment["windows"]["train"]["start"]
    end = experiment["windows"]["test"]["end"]
    training = complete_training_cohort(
        snapshot, experiment["scope"], cohort["entities"], start, end
    )
    method = seal["payload"]["selected"]
    destination = destination.resolve()
    if destination.exists():
        raise FileExistsError(destination)
    with TemporaryDirectory(dir=destination.parent) as temporary:
        staged = Path(temporary) / "bundle"
        staged.mkdir()
        models = {}
        for entity, history in training.items():
            artifact = build_artifact(experiment, registry, seal, report, history)
            data = (json.dumps(artifact, allow_nan=False, sort_keys=True) + "\n").encode()
            decode_artifact(
                data, expected_identity=artifact["identity"], algorithm=method, fit_end=end
            )
            name = f"{uuid5(NAMESPACE_URL, seal['sha256'] + '/' + entity)}.json"
            (staged / name).write_bytes(data)
            models[entity] = {"file": name, "sha256": sha256(data).hexdigest()}
        manifest = {
            "stage": "experimental_bundle",
            "experiment_id": experiment["experiment_id"],
            "selection_sha256": seal["sha256"],
            "algorithm": method,
            "fit_end": end,
            "models": models,
        }
        (staged / "manifest.json").write_text(
            json.dumps(manifest, indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
        staged.rename(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("experiment", "registry", "csv", "profile", "run", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()

    def load(path):
        return json.loads(path.read_bytes())

    experiment, registry = load(args.experiment), load(args.registry)
    seal = load(args.run / "selection.json")
    verify_selection(seal, experiment, registry)
    receipt = load(args.run / "test-receipt.json")
    if receipt != {"experiment_id": experiment["experiment_id"], "seal": seal["sha256"]}:
        raise ValueError("Test claim receipt differs from the selection")
    report_bytes = (args.run / "test.json").read_bytes()
    if load(args.run / "test-result-receipt.json") != {
        "selection_sha256": seal["sha256"],
        "report_sha256": sha256(report_bytes).hexdigest(),
    }:
        raise ValueError("Test result receipt differs from the report")
    report = json.loads(report_bytes)
    if report.get("promotion") != "blocked_pending_release_review":
        raise ValueError("Only a test that passed the metric checks can be refit")
    snapshot, _ = _verified_snapshot(
        experiment, args.csv, args.profile, through=experiment["windows"]["test"]["end"]
    )
    refit_bundle(experiment, registry, seal, report, snapshot, args.output)


if __name__ == "__main__":
    main()
