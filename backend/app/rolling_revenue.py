"""Select monthly forecasts on early validation and check on later validation."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

from app.baselines import future_months
from app.model_series import covered_series, load_snapshot
from app.pooled_features import prepare_pooled_features
from app.revenue_exploration import METHODS, SCOPES, predict, summarize

CANDIDATES = (
    *METHODS,
    "median_3",
    "median_6",
    "median_12",
    "seasonal_median_6",
    "seasonal_mean_3",
    "half_mean_3",
    "pooled_share_3",
    "pooled_share_12",
)


def candidates(series):
    values = list(series.values())
    result = {method: predict(method, series, 1)[0] for method in METHODS}
    for window in (3, 6, 12):
        result[f"median_{window}"] = round(median(values[-window:]))
    result["seasonal_median_6"] = round((result["seasonal_naive"] + result["median_6"]) / 2)
    result["seasonal_mean_3"] = round((result["seasonal_naive"] + result["mean_3"]) / 2)
    result["half_mean_3"] = round(result["mean_3"] / 2)
    return result


def fit_scale(pairs):
    """Minimize absolute error of proportional forecasts on the selection period."""
    ratios = sorted((actual / forecast, forecast) for actual, forecast in pairs if forecast > 0)
    weight = sum(forecast for _, forecast in ratios)
    running = 0
    for ratio, forecast in ratios:
        running += forecast
        if running * 2 >= weight:
            return ratio
    return 1.0


def evaluate(snapshot, config, scope):
    frozen = prepare_pooled_features(snapshot, config, scope)
    months = future_months(frozen.cutoff, 6)
    window = config["validation"]
    if (months[0], months[-1]) != (window["start"], window["end"]) or window["horizon"] != 6:
        raise ValueError("Expected six validation months after the cohort cutoff")
    if not frozen.eligible_entities or not set(months) <= snapshot.complete:
        raise ValueError("Expected a complete validation window and nonempty cohort")
    source = snapshot.series[scope]
    training = {
        key: covered_series(source[key], snapshot.complete, frozen.fit_start, frozen.cutoff)
        for key in frozen.eligible_entities
    }
    ordered = sorted(training, key=lambda key: (-sum(training[key].values()), key))
    top = set(ordered[: (len(ordered) + 4) // 5])
    segments = {
        key: ("top" if key in top else "other")
        + ("_regular" if sum(value > 0 for value in series.values()) >= 9 else "_sparse")
        for key, series in training.items()
    }
    totals = defaultdict(lambda: [0, 0, dict.fromkeys(CANDIDATES, 0)])
    direct_rows = defaultdict(list)
    calibration_rows = defaultdict(list)
    monthly_deltas = defaultdict(lambda: dict.fromkeys(CANDIDATES, 0))
    for step, month in enumerate(months):
        origin = frozen.cutoff if step == 0 else months[step - 1]
        stage = "select" if step < 3 else "check"
        available = {
            key: covered_series(source[key], snapshot.complete, frozen.fit_start, origin)
            for key in training
        }
        aggregate = Counter()
        for series in available.values():
            aggregate.update(series)
        actual_total = sum(source[key].get(month, 0) for key in training)
        direct = candidates(dict(sorted(aggregate.items())))
        for method, forecast in direct.items():
            direct_rows[stage, method].append((actual_total, forecast))

        shares = {
            window: {key: sum(list(series.values())[-window:]) for key, series in available.items()}
            for window in (3, 12)
        }
        denominators = {window: sum(values.values()) for window, values in shares.items()}
        cohort_estimate = (denominators[3] / 3 + denominators[12] / 12) / 2
        for key, series in available.items():
            actual = source[key].get(month, 0)
            forecasts = candidates(series)
            for window, weights in shares.items():
                denominator = denominators[window]
                forecasts[f"pooled_share_{window}"] = (
                    round(cohort_estimate * weights[key] / denominator) if denominator else 0
                )
            for method in ("mean_3", "mean_6", "tsb"):
                calibration_rows[stage, method].append((actual, forecasts[method]))
            for group in ("all", segments[key]):
                row = totals[stage, group]
                row[0] += actual
                row[1] += 1
                for method, forecast in forecasts.items():
                    row[2][method] += abs(actual - forecast)
                    if stage == "check":
                        monthly_deltas[month, group][method] += forecast - actual
    groups = sorted(set(segments.values()))
    selection = {
        group: min(CANDIDATES, key=totals["select", group][2].__getitem__)
        for group in ("all", *groups)
    }
    actual, count, errors = totals["check", "all"]
    calibration = {}
    for method in ("mean_3", "mean_6", "tsb"):
        scale = fit_scale(calibration_rows["select", method])
        error = sum(
            abs(value - round(scale * forecast))
            for value, forecast in calibration_rows["check", method]
        )
        calibration[method] = {"scale": scale, **summarize(actual, error, count)}
    direct_method = min(
        direct, key=lambda method: sum(abs(a - p) for a, p in direct_rows["select", method])
    )
    direct_scale = fit_scale(direct_rows["select", direct_method])
    direct_check = direct_rows["check", direct_method]
    calibrated_direct = summarize(
        actual, sum(abs(a - round(direct_scale * p)) for a, p in direct_check), len(direct_check)
    )
    calibrated_direct["scale"] = direct_scale
    direct_summary = summarize(actual, sum(abs(a - p) for a, p in direct_check), len(direct_check))
    direct_summary["bias_percent"] = (
        100 * sum(p - a for a, p in direct_check) / actual if actual else None
    )

    coverage = {}
    for label, members in (
        ("regular", [group for group in groups if group.endswith("_regular")]),
        ("top_regular", [group for group in groups if group == "top_regular"]),
    ):
        revenue = sum(totals["check", group][0] for group in members)
        observations = sum(totals["check", group][1] for group in members)
        if observations:
            coverage[label] = {
                "entity_coverage_percent": 100 * observations / count,
                "revenue_coverage_percent": 100 * revenue / actual if actual else None,
                "selected_metrics": summarize(
                    revenue,
                    sum(totals["check", group][2][selection[group]] for group in members),
                    observations,
                ),
                "baseline_metrics": summarize(
                    revenue,
                    sum(totals["check", group][2]["seasonal_naive"] for group in members),
                    observations,
                ),
            }
    segmented_error = sum(totals["check", group][2][selection[group]] for group in groups)
    return {
        "entities": len(training),
        "selection": selection,
        "periods": {"select": months[:3], "check": months[3:]},
        "selection_wape": {
            method: summarize(totals["select", "all"][0], error, totals["select", "all"][1])
            for method, error in totals["select", "all"][2].items()
        },
        "later_comparison": {
            method: summarize(actual, errors[method], count) for method in CANDIDATES
        },
        "later_segmented": summarize(actual, segmented_error, count),
        "later_calibrated": calibration,
        "later_direct_cohort": {
            "selected": direct_method,
            "metrics": direct_summary,
            "calibrated_metrics": calibrated_direct,
        },
        "later_reliability_coverage": coverage,
        "later_cohort_total": {
            method: summarize(
                actual, sum(abs(monthly_deltas[month, "all"][method]) for month in months[3:]), 3
            )
            for method in ("seasonal_naive", selection["all"])
        },
        "later_groups": {
            group: {
                "selected": selection[group],
                "selected_metrics": summarize(
                    totals["check", group][0],
                    totals["check", group][2][selection[group]],
                    totals["check", group][1],
                ),
                "baseline_metrics": summarize(
                    totals["check", group][0],
                    totals["check", group][2]["seasonal_naive"],
                    totals["check", group][1],
                ),
            }
            for group in groups
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("csv", "profile", "experiment", "output"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    config = json.loads(args.experiment.read_text(encoding="utf-8-sig"))
    snapshot = load_snapshot(args.csv, args.profile, through=config["validation"]["end"])
    results = {scope: evaluate(snapshot, config, scope) for scope in SCOPES}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    for scope, output in results.items():
        scores = output["later_comparison"]
        method = output["selection"]["all"]
        print(
            scope,
            method,
            "selected",
            scores[method]["wape_percent"],
            "segmented",
            output["later_segmented"]["wape_percent"],
            "seasonal",
            scores["seasonal_naive"]["wape_percent"],
        )


if __name__ == "__main__":
    main()
