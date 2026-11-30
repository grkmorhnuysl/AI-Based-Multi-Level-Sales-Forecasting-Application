"""Run the existing pooled experiment's development comparison from a training job."""

import hashlib
from datetime import date
from importlib.metadata import version

from psycopg import sql

from app.baselines import ALGORITHMS, future_months
from app.model_series import Snapshot, month_index
from app.monthly_sales import DIMENSIONS, SeriesError
from app.pooled_experiment import (
    FEATURE_TYPES,
    baseline_predictions,
    fit_booster,
    partition_data,
    score,
    select_method,
    xgboost_predictions,
)
from app.pooled_features import prepare_pooled_features

XGBOOST = "xgboost"


def development_data(connection, dataset_id, scope, entity_id, experiment):
    config = experiment["pooled_xgboost"]
    if scope not in config["scopes"]:
        raise SeriesError(422, "ExperimentalMethodUnavailable", "Company uses the baseline methods")
    dataset = connection.execute(
        "SELECT coverage FROM dataset WHERE id = %s", (dataset_id,)
    ).fetchone()
    if dataset is None:
        raise SeriesError(404, "NotFound", "Dataset not found")

    fit, validation = experiment["development_fit"], experiment["validation"]
    expected = {
        fit["start"],
        *future_months(fit["start"], month_index(validation["end"]) - month_index(fit["start"])),
    }
    coverage = dataset[0]
    complete = frozenset(coverage["complete_months"]) & expected
    partial = frozenset(coverage["partial_months"]) & expected
    if expected != complete or partial:
        raise SeriesError(
            422, "InsufficientHistory", "XGBoost requires complete fit and validation months"
        )
    demo_end = month_index(experiment["demo_fit"]["end"])
    demo_months = future_months(validation["end"], demo_end - month_index(validation["end"]))
    if not set(demo_months) <= set(coverage["complete_months"]) - set(coverage["partial_months"]):
        raise SeriesError(
            422, "InsufficientHistory", "Baseline refit requires complete demo months"
        )

    dimension = sql.Identifier(DIMENSIONS[scope])
    observations = {}
    for entity, month, revenue in connection.execute(
        sql.SQL(
            """
            SELECT {dimension}, date_trunc('month', sale_date::timestamp)::date, sum(revenue)
            FROM sale
            WHERE dataset_id = %s AND sale_date >= %s AND sale_date < %s
                  AND {dimension} IS NOT NULL
            GROUP BY 1, 2
            """
        ).format(dimension=dimension),
        (
            dataset_id,
            date.fromisoformat(fit["start"] + "-01"),
            date.fromisoformat(future_months(validation["end"], 1)[0] + "-01"),
        ),
    ):
        observations.setdefault(entity, {})[month.isoformat()[:7]] = int(revenue * 10000)
    fit_entities = {
        entity: series
        for entity, series in observations.items()
        if any(month <= fit["end"] for month in series)
    }
    snapshot = Snapshot(complete, partial, {scope: fit_entities})
    pooled = prepare_pooled_features(snapshot, experiment, scope)
    if (
        not pooled.candidate
        or set(pooled.fitted_codes) != set(pooled.eligible_entities)
        or entity_id not in pooled.fitted_codes
    ):
        raise SeriesError(
            422,
            "InsufficientHistory",
            f"XGBoost requires an eligible selected series, {config['minimum_entities']} eligible "
            f"series and {config['minimum_feature_rows']} fit feature rows",
        )
    return snapshot, pooled


def compare(snapshot, pooled, experiment, dataset_hash):
    fit = experiment["development_fit"]
    codes = pooled.fitted_codes
    training, months, actuals = partition_data(
        snapshot, pooled.scope, codes, fit, experiment["validation"]
    )

    def scored(predictions):
        return score(predictions, actuals, months, fit["end"], "validation")

    baselines = {
        name: scored(baseline_predictions(name, training, len(months))) for name in ALGORITHMS
    }
    candidates = []
    best_booster = None
    best_key = None
    config = experiment["pooled_xgboost"]
    for parameters in config["grid"]:
        booster = fit_booster(pooled.rows, parameters, experiment)
        result = scored(xgboost_predictions(booster, training, codes, months))
        candidates.append({"hyperparameters": parameters, **result})
        key = (result["metrics"]["mae_gbp"], result["metrics"]["rmse_gbp"])
        if best_key is None or key < best_key:
            best_key = key
            best_booster = booster

    selection = select_method(baselines, candidates, experiment["selection"])
    best_candidate = next(
        item for item in candidates if item["hyperparameters"] == selection["best_candidate"]
    )
    model = best_booster.save_raw(raw_format="json")
    summary = {
        "partition": "validation",
        "fit": fit,
        "window": experiment["validation"],
        "series_count": len(codes),
        "excluded_series_count": len(snapshot.series[pooled.scope]) - len(codes),
        "fit_feature_rows": len(pooled.rows),
        "selection": selection,
        "metrics": {
            **{name: value["metrics"] for name, value in baselines.items()},
            XGBOOST: best_candidate["metrics"],
        },
        "artifact_sha256": hashlib.sha256(model).hexdigest(),
        "candidate_status": "ValidationOnly",
    }
    artifact = {
        "summary": summary,
        "dataset_sha256": dataset_hash,
        "experiment_version": experiment["version"],
        "xgboost_version": version("xgboost"),
        "configuration": config,
        "feature_names": [
            "entity_code",
            "lag_1",
            "lag_2",
            "lag_3",
            "previous_three_mean",
            "month_sin",
            "month_cos",
        ],
        "feature_types": FEATURE_TYPES,
        "entity_codes": codes,
        "booster_json": model.decode("utf-8"),
        "baselines": baselines,
        "candidates": candidates,
    }
    return summary, artifact
