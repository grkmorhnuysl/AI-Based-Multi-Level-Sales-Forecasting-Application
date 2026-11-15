"""Produce descriptive Online Retail II charts and a cutoff-bound cohort report."""

import argparse
import json
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from statistics import median

from app.model_series import (
    Snapshot,
    covered_series,
    indexed_month,
    lag_windows,
    load_snapshot,
    month_index,
)
from app.monthly_sales import REQUIRED_MONTHS, REQUIRED_NONZERO_MONTHS


def pounds(units):
    return str(Decimal(units) / 10000)


def describe(snapshot: Snapshot, experiment: dict) -> dict:
    company = snapshot.series["company"]["company"]
    start = experiment["development_fit"]["start"]
    cutoff = experiment["eligibility"]["cohort_cutoff"]
    observed_range = snapshot.complete | snapshot.partial | company.keys()
    first = month_index(min(observed_range))
    last = month_index(max(observed_range))
    months = [indexed_month(index) for index in range(first, last + 1)]
    monthly = []
    season = defaultdict(list)
    for month in months:
        actual = company.get(month, 0 if month in snapshot.complete else None)
        status = (
            "complete"
            if month in snapshot.complete
            else ("partial" if month in snapshot.partial else "unknown")
        )
        index = month_index(month)
        window = [indexed_month(index - offset) for offset in (2, 1, 0)]
        average = None
        if all(previous in snapshot.complete for previous in window):
            total = sum(company.get(previous, 0) for previous in window)
            average = pounds(Decimal(total) / 3)
        monthly.append(
            {
                "month": month,
                "coverage": status,
                "revenue_gbp": None if actual is None else pounds(actual),
                "rolling_3_gbp": average,
            }
        )
        if status == "complete":
            season[month[-2:]].append(actual)

    scope_stats = {}
    for scope, entities in snapshot.series.items():
        lengths = Counter()
        zero_months = total_months = eligible = feature_rows = 0
        for series in entities.values():
            historical = covered_series(series, snapshot.complete, months[0], months[-1])
            lengths[len(historical)] += 1
            total_months += len(historical)
            zero_months += sum(value == 0 for value in historical.values())

            development = covered_series(series, snapshot.complete, start, cutoff)
            if (
                len(development) >= REQUIRED_MONTHS
                and sum(value > 0 for value in development.values()) >= REQUIRED_NONZERO_MONTHS
            ):
                eligible += 1
                feature_rows += sum(1 for _ in lag_windows(development))

        pooled = experiment["pooled_xgboost"]
        scope_stats[scope] = {
            "entities_observed": len(entities),
            "series_length_counts": dict(sorted(lengths.items())),
            "zero_complete_months": zero_months,
            "complete_entity_months": total_months,
            "zero_ratio": zero_months / total_months if total_months else None,
            "eligible_at_cutoff": eligible,
            "feature_rows_at_cutoff": feature_rows,
            "advanced_candidate": (
                eligible >= pooled["minimum_entities"]
                and feature_rows >= pooled["minimum_feature_rows"]
                if scope in pooled["scopes"]
                else None
            ),
        }
    return {
        "development_cutoff": cutoff,
        "monthly": monthly,
        "month_of_year": {
            month: {
                "observations": len(values),
                "min_gbp": pounds(min(values)),
                "median_gbp": pounds(median(map(Decimal, values))),
                "max_gbp": pounds(max(values)),
            }
            for month, values in sorted(season.items())
        },
        "scopes": scope_stats,
    }


def write_chart(report, path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    points = report["monthly"]
    x = list(range(len(points)))
    figure, (history, distribution) = plt.subplots(2, 1, figsize=(11, 7), layout="constrained")
    history.bar(
        x,
        [
            float(point["revenue_gbp"]) if point["revenue_gbp"] is not None else float("nan")
            for point in points
        ],
        color=["#285c92" if point["coverage"] == "complete" else "#c4803e" for point in points],
        label="Observed revenue (orange: incomplete coverage)",
    )
    history.plot(
        x,
        [
            float(point["rolling_3_gbp"]) if point["rolling_3_gbp"] else float("nan")
            for point in points
        ],
        color="#132235",
        linewidth=2,
        label="3 complete-month moving average",
    )
    history.set_xticks(x[::2], [point["month"] for point in points[::2]], rotation=35)
    history.set_ylabel("Revenue (GBP)")
    history.legend()

    statistics = report["month_of_year"]
    positions = [int(month) for month in statistics]
    distribution.vlines(
        positions,
        [float(item["min_gbp"]) for item in statistics.values()],
        [float(item["max_gbp"]) for item in statistics.values()],
        color="#849ab1",
        linewidth=4,
        label="Observed range",
    )
    distribution.scatter(
        positions,
        [float(item["median_gbp"]) for item in statistics.values()],
        color="#285c92",
        label="Median",
    )
    distribution.set(
        xticks=range(1, 13),
        xlabel="Calendar month",
        ylabel="Revenue (GBP)",
        title="Complete months only (up to two observations per month)",
    )
    distribution.legend()
    figure.savefig(path, dpi=150)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("profile", type=Path)
    parser.add_argument("experiment", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    experiment = json.loads(args.experiment.read_text(encoding="utf-8-sig"))
    report = describe(load_snapshot(args.csv, args.profile), experiment)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "monthly.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    write_chart(report, args.output / "monthly.png")


if __name__ == "__main__":
    main()
