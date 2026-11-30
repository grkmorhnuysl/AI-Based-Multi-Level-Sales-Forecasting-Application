"""Evaluate monthly USD spending in a sealed external twelve-month experiment."""

import argparse
import csv
import json
import os
import sys
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path

import numpy as np
import xgboost as xgb

from app import backtest_cohort, baselines, forecast_metrics, model_series
from app.backtest_cohort import cold_start_report, freeze_cohort
from app.baselines import future_months
from app.dominicks_revenue import source_hash, write
from app.experiment_v2 import digest, window
from app.forecast_metrics import ForecastObservation, summarize
from app.model_series import Snapshot, month_index
from app.sealed_backtest import claim_test_period

SCOPES = {"product": "ASIN/ISBN (Product Code)", "customer": "Survey ResponseID"}
BASELINE = "seasonal_naive"
ACTIVITY = "activity_seasonal_median"
ANALOG = "level_adjusted_analog"
LEARNED = "seasonal_analog_quantile"
METHODS = (BASELINE, ACTIVITY, ANALOG, LEARNED)


def months_in(period):
    start, end = period["start"], period["end"]
    return (start, *future_months(start, month_index(end) - month_index(start)))


def load_purchases(path, months):
    allowed = set(months)
    panels = {scope: defaultdict(Counter) for scope in SCOPES}
    observed, exclusions = set(), Counter()
    columns = {"Order Date", "Purchase Price Per Unit", "Quantity", *SCOPES.values()}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not columns <= set(reader.fieldnames or []):
            raise ValueError("Unexpected Open e-commerce purchases header")
        for row in reader:
            month = row["Order Date"][:7]
            if month not in allowed:
                continue
            observed.add(month)
            try:
                quantity = Decimal(row["Quantity"])
                scaled_price = Decimal(row["Purchase Price Per Unit"]) * 10000
                if not all(
                    v.is_finite() and v == v.to_integral_value() for v in (quantity, scaled_price)
                ):
                    raise ValueError("Expected integral quantity and exact four-decimal USD price")
            except (InvalidOperation, ValueError):
                exclusions["invalid_price_or_quantity"] += 1
                continue
            if min(quantity, scaled_price) <= 0:
                exclusions["nonpositive_price_or_quantity"] += 1
                continue
            amount = int(quantity * scaled_price)
            for scope, field in SCOPES.items():
                entity = row[field].strip()
                if entity:
                    panels[scope][entity][month] += amount
                else:
                    exclusions[f"missing_{scope}_id"] += 1
    if observed != allowed:
        raise ValueError("A required covered month is absent from the purchases file")
    return Snapshot(frozenset(observed), frozenset(), panels), dict(exclusions)


def panel_for(snapshot, scope, entities, months):
    source = snapshot.series[scope]
    return np.array([[source[entity].get(month, 0) for month in months] for entity in entities])


def analog_forecast(history):
    recent = history[:, -12:]
    if history.shape[1] < 24:
        return 0.5 * recent + 0.5 * np.median(recent, axis=1, keepdims=True)
    older = history[:, -24:-12]
    coverage = (history[:, :-23] > 0).any(axis=1)
    growth = (10000 + recent.sum(axis=1)) / (10000 + older.sum(axis=1))
    adjusted = older * np.sqrt(np.clip(growth, 0.25, 4))[:, None]
    seasonal = np.where(coverage[:, None], (recent + adjusted) / 2, recent)
    return 0.5 * seasonal + 0.5 * np.median(recent, axis=1, keepdims=True)


def analog_features(history, lead):
    recent = history[:, -12:]
    scale = np.maximum(10000, recent.mean(axis=1))
    older_same_month = history[:, lead - 25] if history.shape[1] >= 24 else np.zeros(len(history))
    features = np.column_stack(
        (
            np.log1p(scale / 10000),
            np.full(len(history), lead / 12),
            recent[:, lead - 1] / scale,
            older_same_month / scale,
            recent[:, -1] / scale,
            recent[:, -3:].mean(axis=1) / scale,
            recent[:, -6:].mean(axis=1) / scale,
            np.median(recent, axis=1) / scale,
            (recent > 0).mean(axis=1),
            (recent[:, -3:] > 0).mean(axis=1),
            recent.max(axis=1) / scale,
        )
    )
    return features.astype(np.float32), scale


def training_examples(history, plan):
    model = plan["model"]
    rules = plan["cohort"]
    positions = np.arange(history.shape[1])
    first = np.where(history > 0, positions, len(positions)).min(axis=1)
    matrices, labels, weights = [], [], []
    for cutoff in range(model["min_prefix"], history.shape[1], model["training_stride_months"]):
        available = history[:, :cutoff]
        eligible = (first <= cutoff - rules["minimum_complete_months"]) & (
            (available > 0).sum(axis=1) >= rules["minimum_nonzero_months"]
        )
        if not eligible.any():
            continue
        for lead in model["training_leads"]:
            target = cutoff + lead - 1
            if target >= history.shape[1]:
                break
            inputs, scale = analog_features(available[eligible], lead)
            matrices.append(inputs)
            labels.append(history[eligible, target] / scale)
            weights.append(np.sqrt(scale / 10000))
    if not matrices:
        raise ValueError("No training rows for seasonal analog quantile")
    return np.concatenate(matrices), np.concatenate(labels), np.concatenate(weights)


def quantile_predictions(history, plan):
    inputs, labels, weights = training_examples(history, plan)
    settings = plan["model"]
    fit = xgb.DMatrix(inputs, label=labels, weight=weights, nthread=2)
    model = xgb.train(
        {
            "objective": "reg:quantileerror",
            "quantile_alpha": 0.5,
            "tree_method": "hist",
            "max_depth": settings["max_depth"],
            "eta": settings["learning_rate"],
            "seed": settings["seed"],
            "nthread": 2,
        },
        fit,
        num_boost_round=settings["rounds"],
    )
    return np.column_stack(
        [
            np.maximum(0, model.inplace_predict(inputs)) * scale
            for inputs, scale in (analog_features(history, lead) for lead in range(1, 13))
        ]
    )


def predict(history, plan, names):
    recent = history[:, -12:]
    activity = np.minimum(
        1, ((recent[:, -3:] > 0).sum(axis=1) + 1) / ((recent[:, :-3] > 0).sum(axis=1) / 3 + 1)
    )
    levels = np.median(recent, axis=1, keepdims=True)
    forecasts = {
        BASELINE: recent,
        ACTIVITY: (0.75 * levels + 0.25 * recent) * activity[:, None],
        ANALOG: analog_forecast(history),
    }
    if LEARNED in names:
        forecasts[LEARNED] = quantile_predictions(history, plan)
    return {name: np.rint(forecasts[name]) for name in names}


def scores(plan, scope, entities, partition, actual, forecasts):
    months = months_in(plan["windows"][partition])
    origin = plan["windows"]["train" if partition == "validation" else "validation"]["end"]
    return {
        name: {
            n: summarize(
                ForecastObservation(
                    plan["experiment_id"],
                    partition,
                    scope,
                    entity,
                    origin,
                    month,
                    i + 1,
                    float(actual[j, i] / 10000),
                    float(amounts[j, i] / 10000),
                    plan["unit"],
                )
                for j, entity in enumerate(entities)
                for i, month in enumerate(months[:n])
            )
            for n in (6, plan["horizon"])
        }
        for name, amounts in forecasts.items()
    }


def pick(plan, report):
    incumbent = report[plan["reference"]][plan["horizon"]]
    if not incumbent["mae"]:
        return plan["reference"]
    eligible = [
        name
        for name, values in report.items()
        if values[plan["horizon"]]["mae"]
        <= incumbent["mae"] * (1 - plan["minimum_relative_mae_improvement"])
        and values[plan["horizon"]]["rmse"] <= incumbent["rmse"]
    ]
    return min(
        eligible, key=lambda name: report[name][plan["horizon"]]["mae"], default=plan["reference"]
    )


def provenance():
    repository = Path(__file__).resolve().parents[2]
    modules = (backtest_cohort, baselines, forecast_metrics, model_series)
    return {
        "files": {
            Path(path).name: source_hash(Path(path))
            for path in (
                __file__,
                *(module.__file__ for module in modules),
                repository / "backend" / "uv.lock",
            )
        },
        "versions": {
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "xgboost": xgb.__version__,
        },
    }


def select(plan, source, directory, key):
    training, evaluation = (months_in(plan["windows"][name]) for name in ("train", "validation"))
    snapshot, exclusions = load_purchases(source, training + evaluation)
    locked, forecasts, report = {}, {}, {}
    for scope in SCOPES:
        manifest, identity, _ = freeze_cohort(snapshot, {**plan, "scope": scope})
        entities = manifest["entities"]
        if not entities:
            raise ValueError("No frozen eligible series")
        history = panel_for(snapshot, scope, entities, training)
        actual = panel_for(snapshot, scope, entities, evaluation)
        methods = scores(
            plan, scope, entities, "validation", actual, predict(history, plan, METHODS)
        )
        method = pick(plan, methods)
        report[scope] = {"selected": method, "metrics": methods}
        locked[scope] = {"selected": method, "cohort_sha256": identity, "entities": len(entities)}
        refit = predict(
            np.column_stack((history, actual)), plan, tuple(dict.fromkeys((BASELINE, method)))
        )
        forecasts.update({f"{scope}_{name}": values for name, values in refit.items()})
    directory.mkdir(parents=True)
    write(directory / "validation.json", {"scopes": report, "exclusions": exclusions})
    with (directory / "test-forecasts.npz").open("xb") as stream:
        np.savez_compressed(stream, **forecasts)
    payload = {
        **key,
        "scopes": locked,
        "validation_sha256": source_hash(directory / "validation.json"),
        "predictions_sha256": source_hash(directory / "test-forecasts.npz"),
    }
    write(directory / "selection.json", {"payload": payload, "sha256": digest(payload)})


def run_test(plan, source, directory, ledger, key):
    selection = json.loads((directory / "selection.json").read_bytes())
    payload, seal = selection["payload"], selection["sha256"]
    if digest(payload) != seal or any(payload.get(name) != value for name, value in key.items()):
        raise ValueError("Changed plan, source, code or seen-period registry")
    for path, name in (
        ("validation.json", "validation_sha256"),
        ("test-forecasts.npz", "predictions_sha256"),
    ):
        if source_hash(directory / path) != payload[name]:
            raise ValueError(f"Changed locked artifact: {path}")
    with np.load(directory / "test-forecasts.npz", allow_pickle=False) as archive:
        forecasts = {}
        for scope, item in payload["scopes"].items():
            methods = tuple(dict.fromkeys((BASELINE, item["selected"])))
            forecasts[scope] = {name: archive[f"{scope}_{name}"] for name in methods}
            if any(
                values.shape != (item["entities"], plan["horizon"])
                or not np.isfinite(values).all()
                or (values < 0).any()
                for values in forecasts[scope].values()
            ):
                raise ValueError("Invalid sealed forecast matrix")
    if (directory / "test-receipt.json").exists():
        raise FileExistsError("This test was already opened")
    ledger = ledger.resolve()
    if os.name == "nt":
        ledger = Path("\\\\?\\" + str(ledger))
    claim_test_period(ledger, {**plan, "data": {"source_id": plan["source_id"]}}, seal)
    write(
        directory / "test-receipt.json",
        {"selection_sha256": seal, "period": plan["windows"]["test"]},
    )
    training, evaluation, test = (
        months_in(plan["windows"][name]) for name in ("train", "validation", "test")
    )
    snapshot, exclusions = load_purchases(source, training + evaluation + test)
    report = {
        "classification": "external_project_held_out",
        "selection_sha256": seal,
        "scopes": {},
        "exclusions": exclusions,
    }
    for scope, item in payload["scopes"].items():
        manifest, identity, _ = freeze_cohort(snapshot, {**plan, "scope": scope})
        if identity != item["cohort_sha256"]:
            raise ValueError("Frozen series changed after selection")
        entities = manifest["entities"]
        actual = panel_for(snapshot, scope, entities, test)
        metrics = scores(plan, scope, entities, "test", actual, forecasts[scope])
        coverage = cold_start_report(snapshot, manifest, test[0], test[-1])
        for group in coverage.values():
            group["spend_usd"] = group.pop("revenue_gbp")
        wape = metrics[item["selected"]][plan["horizon"]]["wape_percent"]
        report["scopes"][scope] = {
            "selected": item["selected"],
            "metrics": metrics,
            "coverage": coverage,
            "under_wape_target": wape is not None and wape < plan["wape_target_percent"],
        }
    write(directory / "test.json", report)
    write(
        directory / "test-result-receipt.json",
        {
            "selection_sha256": seal,
            "report_sha256": source_hash(directory / "test.json"),
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("select", "test"))
    for name in ("source", "plan", "registry", "directory"):
        parser.add_argument(name, type=Path)
    parser.add_argument(
        "--ledger", type=Path, default=Path("artifacts/evaluations/v2/.test-ledger")
    )
    args = parser.parse_args()
    plan = json.loads(args.plan.read_bytes())
    registry = json.loads(args.registry.read_bytes())
    train, validation, test = (
        window(plan["windows"][name]) for name in ("train", "validation", "test")
    )
    if (
        plan["unit"] != "USD"
        or tuple(plan["scopes"]) != tuple(SCOPES)
        or tuple(plan["candidates"]) != METHODS
        or plan["reference"] != BASELINE
        or len(train) < 24
        or len(validation) != 12
        or len(test) != 12
        or plan["horizon"] != 12
        or plan["cohort"]["cutoff"] != plan["windows"]["train"]["end"]
        or max(train) + 1 != min(validation)
        or max(validation) + 1 != min(test)
        or not plan["require_rmse_no_worse"]
        or registry["version"] != "2"
    ):
        raise ValueError("Invalid annual USD research plan")
    if any(p["source_id"] == plan["source_id"] and window(p) & test for p in registry["periods"]):
        raise ValueError("The test period is registered as seen")
    actual_hash = source_hash(args.source)
    if actual_hash != plan["source_sha256"]:
        raise ValueError("Purchase data hash differs from the registered source")
    key = {
        "plan_sha256": digest(plan),
        "registry_sha256": digest(registry),
        "source_sha256": actual_hash,
        "provenance": provenance(),
    }
    if args.stage == "select":
        select(plan, args.source, args.directory, key)
    else:
        run_test(plan, args.source, args.directory, args.ledger, key)


if __name__ == "__main__":
    main()
