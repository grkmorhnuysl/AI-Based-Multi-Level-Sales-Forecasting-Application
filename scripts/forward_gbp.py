"""Fixed-origin GBP forecasts. Run with PYTHONPATH=backend from the project root."""

import csv
import json
from pathlib import Path

import numpy as np
import xgboost as xgb
from app.baselines import future_months
from app.model_series import load_snapshot
from app.pooled_features import prepare_pooled_features


def features(history, lead):
    recent = history[:, -6:]
    level = recent.mean(axis=1) + 100000
    ratios = recent / level[:, None]
    return np.column_stack(
        [
            np.log(level),
            ratios,
            np.sort(ratios, axis=1),
            (recent > 0).sum(axis=1),
            np.full(len(level), lead),
        ]
    ), level


def forecast(history, horizon, scope, company):
    if history.shape[1] < 12 or not 1 <= horizon <= 12:
        raise ValueError("Expected a full seasonal cycle and a 1–12 month horizon")
    seasonal = history[:, -12:][:, :horizon]
    if scope in ("company", "country"):
        # Shrink the observed year-on-year growth toward a flat annual profile.
        overlap = history.shape[1] - 12
        if not overlap:
            return seasonal.copy()
        previous = history[:, :overlap].sum()
        growth = history[:, 12:].sum() / previous if previous else 1
        return np.rint(seasonal * (1 + 0.5 * np.clip(growth - 1, -0.5, 0.5)))
    samples, targets, weights = [], [], []
    for origin in range(6, history.shape[1]):
        for lead in range(1, min(12, history.shape[1] - origin) + 1):
            x, scale = features(history[:, :origin], lead)
            samples.append(x)
            targets.append(np.minimum(history[:, origin + lead - 1] / scale, 5))
            weights.append(np.sqrt(scale))
    w = np.concatenate(weights)
    model = xgb.train(
        {
            "max_depth": 4,
            "eta": 0.07,
            "objective": "reg:quantileerror",
            "quantile_alpha": 0.60,
            "nthread": 3,
            "seed": 42,
        },
        xgb.DMatrix(
            np.vstack(samples),
            label=np.concatenate(targets),
            weight=w / w.mean(),
            nthread=3,
        ),
        90,
    )
    if company.shape != (history.shape[1],) or np.any(company <= 0):
        raise ValueError(
            "Company totals must be positive and limited to the training window"
        )
    share = history.sum(axis=0) / company
    prior = share[-9:-6].mean()
    decay = np.clip((share[-3:].mean() / prior) ** (1 / 6), 0.94, 1) if prior else 1
    predictions = []
    for lead in range(1, horizon + 1):
        x, scale = features(history, lead)
        values = np.maximum(model.inplace_predict(x), 0) * scale
        # Project the frozen cohort's share of the company, allowing for attrition.
        budget = company[lead - 13] * share[-3:].mean() * decay ** (lead + 1)
        if values.sum():
            values *= budget / values.sum()
        predictions.append(values)
    return np.rint(np.column_stack(predictions))


def scores(actual, predicted):
    delta = predicted - actual
    return [
        round(float(100 * v / actual.sum()), 3) for v in (abs(delta).sum(), delta.sum())
    ]


def run():
    directory = Path("data/canonical")
    snapshot = load_snapshot(
        directory / "online_retail_II.csv", directory / "online_retail_II.profile.json"
    )
    config = json.loads(Path("docs/contracts/experiment-v1.json").read_text())
    months = sorted(snapshot.complete)
    if months != future_months("2009-11", 24):
        raise ValueError("Expected December 2009 through November 2011")
    company = np.array([snapshot.series["company"]["company"][m] for m in months])
    output = Path("artifacts/evaluations")
    output.mkdir(parents=True, exist_ok=True)
    with (
        (output / "forward-gbp.csv").open("w", newline="", encoding="utf8") as file,
        (output / "product-plan.csv").open("w", newline="", encoding="utf8") as plan,
    ):
        products = csv.writer(plan)
        products.writerow(["month", "product", "forecast_units"])
        writer = csv.writer(file)
        writer.writerow(
            [
                "scope",
                "entity",
                "origin",
                "month",
                "forecast_units",
                "actual_units",
                "seasonal_units",
            ]
        )
        for scope in ("company", "country", "product", "customer"):
            entities = (
                ("company",)
                if scope == "company"
                else prepare_pooled_features(snapshot, config, scope).eligible_entities
            )
            matrix = np.array(
                [
                    [snapshot.series[scope][key].get(m, 0) for m in months]
                    for key in entities
                ],
                dtype=float,
            )
            for end, horizon in [(12, 12), (18, 6), (24, 12)]:
                history = matrix[:, :end]
                pred = forecast(history, horizon, scope, company[:end])
                seasonal = history[:, -12:][:, :horizon]
                actual = matrix[:, end : end + horizon]
                if end < 24:
                    print(
                        scope,
                        len(entities),
                        months[end - 1],
                        horizon,
                        scores(actual, seasonal),
                        scores(actual, pred),
                        flush=True,
                    )
                for j, month in enumerate(future_months(months[end - 1], horizon)):
                    if end == 24 and scope == "product":
                        products.writerows(
                            (month, key, int(pred[i, j]))
                            for i, key in enumerate(entities)
                        )
                    writer.writerows(
                        (
                            scope,
                            key,
                            months[end - 1],
                            month,
                            int(pred[i, j]),
                            int(actual[i, j]) if end < 24 else "",
                            int(seasonal[i, j]),
                        )
                        for i, key in enumerate(entities)
                    )


if __name__ == "__main__":
    run()
