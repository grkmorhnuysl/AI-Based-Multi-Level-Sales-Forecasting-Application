"""Compare pooled XGBoost candidates and evaluate the locked methods."""

import argparse
import hashlib
import json
import math
import platform
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

from app.backtest import complete_training_cohort
from app.baselines import ALGORITHMS, Baseline, future_months, metrics
from app.model_series import lag_windows, load_snapshot, month_index
from app.pooled_features import FeatureRow, _write_frozen, prepare_pooled_features

FEATURE_TYPES = ("c", "q", "q", "q", "q", "q", "q")
SEALED_XGBOOST = {
    "xgboost_depth2_50": {"max_depth": 2, "n_estimators": 50},
    "xgboost_depth3_100": {"max_depth": 3, "n_estimators": 100},
}


def feature_vector(code, month, previous):
    angle = (month_index(month) % 12) * math.tau / 12
    return [
        code,
        *(value / 10000 for value in previous),
        sum(previous) / 30000,
        math.sin(angle),
        math.cos(angle),
    ]


def fit_rows(series, codes):
    for entity, code in codes.items():
        for month, actual, previous in lag_windows(series[entity]):
            yield FeatureRow(
                code,
                month,
                actual,
                *previous,
                sum(previous) / 3,
                *feature_vector(code, month, previous)[-2:],
            )


def fit_booster(rows, hyperparameters, experiment):
    import numpy as np
    import xgboost as xgb

    matrix = np.asarray(
        [
            [
                row.entity_code,
                row.lag_1_units / 10000,
                row.lag_2_units / 10000,
                row.lag_3_units / 10000,
                row.previous_three_mean_units / 10000,
                row.month_sin,
                row.month_cos,
            ]
            for row in rows
        ],
        dtype=np.float32,
    )
    data = xgb.DMatrix(
        matrix,
        label=[row.actual_units / 10000 for row in rows],
        feature_types=list(FEATURE_TYPES),
        enable_categorical=True,
        nthread=1,
    )
    config = experiment["pooled_xgboost"]
    parameters = {
        name: config[name]
        for name in (
            "learning_rate",
            "objective",
            "subsample",
            "colsample_bytree",
        )
    }
    parameters.update(
        max_depth=hyperparameters["max_depth"],
        seed=config["random_state"],
        nthread=config["n_jobs"],
        tree_method="hist",
        device="cpu",
    )
    return xgb.train(parameters, data, num_boost_round=hyperparameters["n_estimators"])


def recursive_forecast(series, codes, months, predict):
    history = {entity: list(values.values())[-3:] for entity, values in series.items()}
    if any(len(values) != 3 for values in history.values()):
        raise ValueError("Every entity requires three complete lag months")
    result = {entity: [] for entity in codes}
    for month in months:
        features = [
            feature_vector(code, month, history[entity][::-1]) for entity, code in codes.items()
        ]
        for entity, value in zip(codes, predict(features), strict=True):
            if not math.isfinite(value):
                raise ValueError("Forecast returned a non-finite value")
            units = max(0, round(float(value) * 10000))
            result[entity].append(units)
            history[entity] = [*history[entity][-2:], units]
    return result


def xgboost_predictions(model, series, codes, months):
    import numpy as np
    import xgboost as xgb

    def predict(features):
        matrix = xgb.DMatrix(
            np.asarray(features, dtype=np.float32),
            feature_types=list(FEATURE_TYPES),
            enable_categorical=True,
            nthread=1,
        )
        return model.predict(matrix, validate_features=True)

    return recursive_forecast(series, codes, months, predict)


def sealed_predictions(series, months, methods, seed):
    selected = [method for method in methods if method in SEALED_XGBOOST]
    if not selected:
        return {}
    from app.experiment_contracts import load_contract

    config = load_contract("1")
    config["pooled_xgboost"]["random_state"] = seed
    codes = {entity: index for index, entity in enumerate(sorted(series))}
    inputs = list(fit_rows(series, codes))
    return {
        method: xgboost_predictions(
            fit_booster(inputs, SEALED_XGBOOST[method], config), series, codes, months
        )
        for method in selected
    }


def partition_data(snapshot, scope, codes, fit, scoring):
    source = snapshot.series[scope]
    months = future_months(fit["end"], scoring["horizon"])
    if not months or (months[0], months[-1]) != (scoring["start"], scoring["end"]):
        raise ValueError("Scoring window must directly follow training")
    if not codes:
        raise ValueError("Expected a nonempty frozen cohort")
    training = complete_training_cohort(snapshot, scope, codes, fit["start"], fit["end"])
    if not set(months) <= snapshot.complete - snapshot.partial:
        raise ValueError("Scoring includes a month without complete coverage")
    actuals = {entity: [source[entity].get(month, 0) for month in months] for entity in codes}
    return training, months, actuals


def score(predictions, actuals, months, origin, partition):
    records = [
        {
            "entity_id": entity,
            "target_month": month,
            "origin": origin,
            "horizon": step,
            "partition": partition,
            "actual_units": actual,
            "prediction_units": prediction,
        }
        for entity in actuals
        for step, (month, actual, prediction) in enumerate(
            zip(months, actuals[entity], predictions[entity], strict=True), start=1
        )
    ]
    per_entity = {entity: metrics(actuals[entity], predictions[entity]) for entity in actuals}
    per_horizon = {
        str(step + 1): metrics(
            [actuals[entity][step] for entity in actuals],
            [predictions[entity][step] for entity in actuals],
        )
        for step in range(len(months))
    }
    return {
        "metrics": metrics(
            [row["actual_units"] for row in records], [row["prediction_units"] for row in records]
        ),
        "mean_entity_mae_gbp": math.fsum(item["mae_gbp"] for item in per_entity.values())
        / len(per_entity),
        "per_entity": per_entity,
        "per_horizon": per_horizon,
        "predictions": records,
    }


def select_method(baselines, candidates, selection):
    winner = min(
        ALGORITHMS,
        key=lambda name: (
            baselines[name]["metrics"]["mae_gbp"],
            name != selection["baseline_tie_winner"],
        ),
    )
    best = min(
        candidates,
        key=lambda item: (
            item["metrics"]["mae_gbp"],
            item["metrics"]["rmse_gbp"],
        ),
    )
    incumbent = baselines[winner]["metrics"]
    mae = incumbent["mae_gbp"]
    improvement = (mae - best["metrics"]["mae_gbp"]) / mae if mae else 0
    promote = (
        mae > 0
        and improvement >= selection["minimum_relative_mae_improvement"]
        and (
            not selection["require_rmse_no_worse"]
            or best["metrics"]["rmse_gbp"] <= incumbent["rmse_gbp"]
        )
    )
    return {
        "method": "xgboost" if promote else winner,
        "baseline": winner,
        "hyperparameters": best["hyperparameters"] if promote else None,
        "best_candidate": best["hyperparameters"],
        "relative_mae_improvement": improvement,
        "reason": "PromotionThresholdsMet" if promote else "BaselineRetained",
    }


def baseline_predictions(name, training, horizon):
    return {
        entity: Baseline.fit(name, series).forecast(horizon) for entity, series in training.items()
    }


def experiment_scope(snapshot, experiment, scope, stage, locked=None):
    pooled = prepare_pooled_features(snapshot, experiment, scope)
    codes = pooled.fitted_codes
    if not pooled.candidate or set(codes) != set(pooled.eligible_entities):
        raise ValueError(f"{scope}: frozen cohort does not meet pooled experiment requirements")
    fit = experiment["development_fit" if stage == "validation" else "test_fit"]
    training, months, actuals = partition_data(snapshot, scope, codes, fit, experiment[stage])

    def scored(predictions):
        return score(predictions, actuals, months, fit["end"], stage)

    names = ALGORITHMS if stage == "validation" else (locked["baseline"],)
    baselines = {name: scored(baseline_predictions(name, training, len(months))) for name in names}
    if stage == "validation":
        candidates = []
        for parameters in experiment["pooled_xgboost"]["grid"]:
            model = fit_booster(pooled.rows, parameters, experiment)
            result = scored(xgboost_predictions(model, training, codes, months))
            candidates.append({"hyperparameters": parameters, **result})
        selection = select_method(baselines, candidates, experiment["selection"])
        return {"baselines": baselines, "candidates": candidates, "selection": selection}
    if locked["method"] == "xgboost":
        model = fit_booster(list(fit_rows(training, codes)), locked["hyperparameters"], experiment)
        selected = scored(xgboost_predictions(model, training, codes, months))
    else:
        selected = baselines[locked["baseline"]]
    return {"baseline": baselines[locked["baseline"]], "selected": selected, "selection": locked}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def json_bytes(value):
    return (json.dumps(value, indent=2, allow_nan=False) + "\n").encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("validation", "test"))
    parser.add_argument("csv", type=Path)
    parser.add_argument("profile", type=Path)
    parser.add_argument("experiment", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    experiment = json.loads(args.experiment.read_text(encoding="utf-8-sig"))
    profile = json.loads(args.profile.read_text(encoding="utf-8-sig"))
    dependency_lock = Path(__file__).resolve().parents[1] / "uv.lock"
    identity = {
        "canonical_sha256": profile["canonical_sha256"],
        "profile_sha256": digest(args.profile),
        "experiment_sha256": digest(args.experiment),
        "implementation_sha256": {
            name: digest(Path(__file__).with_name(name))
            for name in (
                "pooled_experiment.py",
                "pooled_features.py",
                "model_series.py",
                "baselines.py",
            )
        },
        "xgboost_version": version("xgboost"),
        "numpy_version": version("numpy"),
        "python_version": platform.python_version(),
        "dependency_lock_sha256": digest(dependency_lock) if dependency_lock.exists() else None,
        "seed": experiment["pooled_xgboost"]["random_state"],
        "threads": experiment["pooled_xgboost"]["n_jobs"],
        "reproduction_absolute_tolerance_gbp": 0,
        "feature_types": list(FEATURE_TYPES),
        "unknown_entity_policy": "reject_unseen_entity",
        "negative_prediction_policy": "clip_to_zero",
    }
    args.output.mkdir(parents=True, exist_ok=True)
    lock_path = args.output / "selection.json"
    result_path = args.output / f"{args.stage}.json"
    lock = None
    if args.stage == "test":
        if result_path.exists():
            parser.error("The independent test result is already recorded")
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        if lock["identity"] != identity or lock["validation_sha256"] != digest(
            args.output / "validation.json"
        ):
            parser.error("The locked selection does not match this experiment")
    started = perf_counter()
    snapshot = load_snapshot(args.csv, args.profile, through=experiment[args.stage]["end"])
    report = {
        scope: experiment_scope(
            snapshot, experiment, scope, args.stage, None if lock is None else lock["scopes"][scope]
        )
        for scope in experiment["pooled_xgboost"]["scopes"]
    }
    content = json_bytes(report)
    _write_frozen(result_path, content)
    if args.stage == "validation":
        _write_frozen(
            lock_path,
            json_bytes(
                {
                    "identity": identity,
                    "validation_sha256": hashlib.sha256(content).hexdigest(),
                    "scopes": {scope: value["selection"] for scope, value in report.items()},
                }
            ),
        )
    elapsed = perf_counter() - started
    runtime_path = args.output / f"{args.stage}.runtime.json"
    if not runtime_path.exists():
        _write_frozen(runtime_path, json_bytes({"elapsed_seconds": elapsed, "identity": identity}))
    print(f"{args.stage} runtime: {elapsed:.2f}s")
    for scope, value in report.items():
        print(scope, json.dumps(value["selection"]))


if __name__ == "__main__":
    main()
