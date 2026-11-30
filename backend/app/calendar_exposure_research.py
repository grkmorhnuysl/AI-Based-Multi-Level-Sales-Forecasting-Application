"""Test trading-weekday exposure for company and country seasonal forecasts."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from app.baselines import future_months
from app.canonical_csv import money_units
from app.forecast_metrics import ForecastObservation, fixed_horizon_metrics
from app.model_series import load_snapshot
from app.pooled_features import prepare_pooled_features


def day_counts(month):
    first = date.fromisoformat(month + "-01")
    last = date.fromisoformat(future_months(month, 1)[0] + "-01")
    return np.bincount(
        [(first + timedelta(days=i)).weekday() for i in range((last - first).days)],
        minlength=7,
    )


def weekday_sales(path, last):
    days = defaultdict(Counter)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["sale_date"][:7] > last:
                continue
            day = date.fromisoformat(row["sale_date"])
            units = money_units(row["revenue"])
            days[None][day] += units
            if row["country"]:
                days[row["country"]][day] += units
    return days


def learned_weekdays(daily, months):
    template = np.ones(7)
    observations = []
    exposures = {month: day_counts(month) for month in months}
    local = defaultdict(lambda: np.zeros(7))
    for day, units in daily.items():
        month = day.isoformat()[:7]
        if month in exposures:
            local[month][day.weekday()] += units
    for month, totals in local.items():
        if totals.sum() > 0:
            normalized = totals / exposures[month]
            observations.append(normalized / normalized.mean())
    if observations:
        # Pool sparse weekdays toward a uniform rate.
        template = (np.sum(observations, axis=0) + 2) / (len(observations) + 2)
    return template


def evaluate(snapshot, daily, entities, start, origin, horizon):
    targets = future_months(origin, horizon)
    months = [
        month for month in sorted(snapshot.complete - snapshot.partial) if start <= month <= origin
    ]
    tail = months[-12:]
    global_pattern = learned_weekdays(daily[None], months)
    data = defaultdict(list)
    for scope, keys in entities.items():
        for entity in keys:
            key = None if scope == "company" else entity
            own_pattern = learned_weekdays(daily[key], months)
            local = 0.75 * global_pattern + 0.25 * own_pattern
            observations = snapshot.series[scope][entity]
            for i, month in enumerate(targets):
                prior = tail[i]
                ref = observations.get(prior, 0) / 10000
                actual = observations.get(month, 0) / 10000
                old, new = day_counts(prior), day_counts(month)
                for name, estimate in (
                    ("seasonal_naive", ref),
                    ("weekday_exposure", ref * (new @ local) / (old @ local)),
                    ("half_weekday_exposure", 0.5 * ref * (1 + (new @ local) / (old @ local))),
                ):
                    data[scope, name].append(
                        ForecastObservation(
                            "calendar-exposure",
                            targets[0],
                            scope,
                            entity,
                            origin,
                            month,
                            i + 1,
                            actual,
                            float(estimate),
                            "GBP",
                        )
                    )
    return {
        scope: {
            name: fixed_horizon_metrics(rows) for (key, name), rows in data.items() if key == scope
        }
        for scope in entities
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("csv", "profile", "experiment", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    experiment = json.loads(args.experiment.read_text(encoding="utf-8"))
    snapshot = load_snapshot(args.csv, args.profile)
    fit = experiment["development_fit"]
    test_fit = experiment["test_fit"]
    countries = prepare_pooled_features(snapshot, experiment, "country").eligible_entities
    daily = weekday_sales(args.csv, test_fit["end"])
    result = {
        data["end"]: evaluate(
            snapshot,
            daily,
            {"company": ("company",), "country": countries},
            data["start"],
            data["end"],
            horizon,
        )
        for data, horizon in ((fit, 12), (test_fit, experiment["test"]["horizon"]))
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
