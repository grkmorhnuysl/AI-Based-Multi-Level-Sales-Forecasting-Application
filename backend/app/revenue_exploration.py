"""Compare simple revenue forecasts on the existing F09 validation window."""

import argparse
import json
from pathlib import Path

from app.baselines import Baseline, future_months
from app.model_series import covered_series, load_snapshot
from app.pooled_features import prepare_pooled_features

METHODS = ("seasonal_naive", "mean_3", "mean_6", "tsb")
TSB_ALPHA = 0.2
SCOPES = ("product", "customer")


def predict(method, series, horizon):
    if method == "seasonal_naive":
        return Baseline.fit(method, series).forecast(horizon)
    values = list(series.values())
    if method in {"mean_3", "mean_6"}:
        count = 3 if method == "mean_3" else 6
        estimate = sum(values[-count:]) / count
    elif method == "tsb":
        probability, amount = 1.0, values[0]
        for value in values[1:]:
            probability += TSB_ALPHA * (int(value > 0) - probability)
            if value > 0:
                amount += TSB_ALPHA * (value - amount)
        estimate = probability * amount
    else:
        raise ValueError(f"Unknown method: {method}")
    return [round(estimate)] * horizon


def summarize(actual_total, errors, count):
    return {
        "observations": count,
        "actual_gbp": actual_total / 10000,
        "wape_percent": 100 * errors / actual_total if actual_total else None,
        "mae_gbp": errors / count / 10000,
    }


def compare(snapshot, experiment, scope):
    frozen = prepare_pooled_features(snapshot, experiment, scope)
    entities = frozen.eligible_entities
    start, cutoff = frozen.fit_start, frozen.cutoff
    source = snapshot.series[scope]
    months = future_months(cutoff, experiment["validation"]["horizon"])
    validation = experiment["validation"]
    if len(months) != 6 or (months[0], months[-1]) != (validation["start"], validation["end"]):
        raise ValueError("Expected six consecutive validation months after the cohort cutoff")
    if not entities or any(month not in snapshot.complete for month in months):
        raise ValueError("Expected an eligible cohort and fully covered validation months")
    ranked = sorted(
        entities,
        key=lambda entity: (
            -sum(
                value
                for month, value in source[entity].items()
                if start <= month <= cutoff and month in snapshot.complete
            ),
            entity,
        ),
    )
    top = set(ranked[: (len(ranked) + 4) // 5])
    groups = {"all": set(entities), "top_revenue_20_percent": top}
    totals = {}
    for protocol in ("rolling_one_month", "fixed_six_months"):
        totals[protocol] = {group: [0, 0, dict.fromkeys(METHODS, 0)] for group in groups}
        origins = [cutoff, *months[:-1]] if protocol == "rolling_one_month" else [cutoff]
        horizon = 1 if protocol == "rolling_one_month" else len(months)
        for origin in origins:
            dates = future_months(origin, horizon)
            for entity in entities:
                series = covered_series(source[entity], snapshot.complete, start, origin)
                actuals = [source[entity].get(month, 0) for month in dates]
                errors = {
                    method: sum(
                        abs(actual - forecast)
                        for actual, forecast in zip(
                            actuals, predict(method, series, horizon), strict=True
                        )
                    )
                    for method in METHODS
                }
                for group, members in groups.items():
                    if entity in members:
                        row = totals[protocol][group]
                        row[0] += sum(actuals)
                        row[1] += horizon
                        for method in METHODS:
                            row[2][method] += errors[method]
    return {
        protocol: {
            group: {method: summarize(actual, errors[method], count) for method in METHODS}
            for group, (actual, count, errors) in results.items()
        }
        for protocol, results in totals.items()
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("csv", "profile", "experiment", "output"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    config = json.loads(args.experiment.read_text(encoding="utf-8-sig"))
    snapshot = load_snapshot(args.csv, args.profile, through=config["validation"]["end"])
    report = {
        "validation": config["validation"],
        "tsb_alpha": TSB_ALPHA,
        "scopes": {scope: compare(snapshot, config, scope) for scope in SCOPES},
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for scope, protocols in report["scopes"].items():
        for protocol, groups in protocols.items():
            for group, scores in groups.items():
                print(
                    scope,
                    protocol,
                    group,
                    {
                        name: round(result["wape_percent"], 2)
                        if result["wape_percent"] is not None
                        else None
                        for name, result in scores.items()
                    },
                )


if __name__ == "__main__":
    main()
