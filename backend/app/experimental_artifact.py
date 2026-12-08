"""Identity-bound experimental artifacts built only from an accepted sealed test."""

import json
from dataclasses import dataclass

from app.baselines import Baseline
from app.experiment_v2 import digest, verify_selection
from app.forecast_promotion import CANDIDATES
from app.median_model import fit_median

CHECKS = {"mae", "rmse", "wape", "bias", "high_volume", "sparse"}


@dataclass(frozen=True)
class ExperimentalBaseline:
    algorithm: str
    fit_end: str
    seasonal_tail: tuple[int, ...]
    median_level: int

    def forecast(self, horizon):
        seasonal = [self.seasonal_tail[i % 12] for i in range(horizon)]
        if self.algorithm == "seasonal_naive":
            return seasonal
        if self.algorithm == "median_12":
            return [self.median_level] * horizon
        weight = 2 if self.algorithm == "half_seasonal_median" else 1
        return [
            round((weight * value + (4 - weight) * self.median_level) / 4) for value in seasonal
        ]


def model_identity(experiment, seal):
    return {
        "experiment_id": experiment["experiment_id"],
        "protocol_sha256": digest(experiment),
        "selection_sha256": seal["sha256"],
        "dataset_sha256": experiment["data"]["canonical_sha256"],
        "scope": experiment["scope"],
        "target": experiment["target"],
        "unit": experiment["unit"],
    }


def build_artifact(experiment, registry, seal, report, training):
    verify_selection(seal, experiment, registry)
    payload = seal["payload"]
    selected = payload["selected"]
    checks = report.get("checks", {})
    required_checks = (
        CHECKS - {"high_volume", "sparse"} if experiment["scope"] == "company" else CHECKS
    )
    if (
        report.get("selection_sha256") != seal["sha256"]
        or report.get("promotion") != "blocked_pending_release_review"
        or set(checks) != required_checks
        or any(passed is not True for passed in checks.values())
        or payload["fitted_parameters"]
        or selected not in CANDIDATES
    ):
        raise ValueError("An accepted test for the same uncalibrated selection is required")
    fit = Baseline.fit("seasonal_naive", training)
    if fit.fit_end != experiment["windows"]["test"]["end"]:
        raise ValueError("Refitting must end at the locked test boundary")
    return {
        "version": 2,
        "identity": model_identity(experiment, seal),
        "algorithm": selected,
        "fit_end": fit.fit_end,
        "seasonal_tail": fit.tail,
        "median_level": fit_median(training).tail[0],
        "test_report_sha256": digest(report),
    }


def decode_artifact(payload, *, expected_identity, algorithm, fit_end):
    document = json.loads(payload)
    values = document["seasonal_tail"]
    level = document["median_level"]
    if (
        type(document["version"]) is not int
        or document["version"] != 2
        or document["identity"] != expected_identity
        or document["algorithm"] != algorithm
        or algorithm not in CANDIDATES
        or document["fit_end"] != fit_end
        or not isinstance(values, list)
        or len(values) != 12
        or any(type(value) is not int or value < 0 for value in (*values, level))
    ):
        raise ValueError("Invalid or incompatible v2 artifact")
    return ExperimentalBaseline(algorithm, fit_end, tuple(values), level)
