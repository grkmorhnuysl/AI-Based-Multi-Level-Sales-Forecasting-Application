"""Develop and open a single, sealed fixed-year Iowa sales forecast experiment."""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
from app import forecast_metrics
from iowa_history_source import aggregate, digest, normalized, write_json

SCOPES = ("company", "region", "product", "customer")
CONTRACT = (
    Path(__file__).resolve().parents[1] / "docs/contracts/iowa-long-history-v1.json"
)
CODE = (
    Path(__file__),
    Path(__file__).with_name("iowa_history_source.py"),
    Path(forecast_metrics.__file__),
)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def panel_columns(table, scope, months, column="cents"):
    data = table.loc[table.scope.eq(scope), ["month", "entity", column]]
    return (
        data.pivot(index="month", columns="entity", values=column)
        .reindex(months)
        .fillna(0)
    )


def month_starts(months):
    return np.array([f"{month}-01" for month in months], dtype="datetime64[D]")


def weekdays(months):
    days = month_starts(months)
    ends = (days.astype("datetime64[M]") + np.timedelta64(1, "M")).astype(
        "datetime64[D]"
    )
    return np.busday_count(days, ends)[:, None]


def model_predictions(train, fit_dates, target_dates):
    year_blocks = train.reshape(-1, 12, train.shape[1])
    ages = np.arange(len(year_blocks) - 1, -1, -1)
    weights = 2.0 ** (-ages / 2)
    last = train[-12:]
    avg = np.average(year_blocks, axis=0, weights=weights)
    season_rate = (train / weekdays(fit_dates)).reshape(year_blocks.shape)
    level = train[:12].mean(axis=0)
    seasonal = train[:12] - level
    for index in range(12, len(train)):
        slot = index % 12
        innovation = train[index] - (level + seasonal[slot])
        level += 0.30 * innovation
        seasonal[slot] += 0.15 * innovation
    annual_difference = train[12:] - train[:-12]
    arima_shift = annual_difference.mean(axis=0) if len(annual_difference) else 0

    activity = np.mean(train[:12] > 0, axis=0)
    positive_amount = np.sum(train[:12], axis=0) / np.maximum(
        1, np.sum(train[:12] > 0, axis=0)
    )
    for row in train[12:]:
        active = row > 0
        activity += 0.15 * (active - activity)
        positive_amount += 0.20 * active * (row - positive_amount)

    annual = year_blocks.sum(axis=1)
    local_share = avg / np.maximum(1e-12, avg.sum(axis=0))
    portfolio = year_blocks.sum(axis=2)
    shape = portfolio / np.maximum(1e-12, portfolio.sum(axis=1, keepdims=True))
    share = np.average(shape, axis=0, weights=weights)[:, None]
    credibility = np.sum(annual > 0, axis=0) / (np.sum(annual > 0, axis=0) + 2)
    # A year's recent level gets most weight, while older years inform seasonal shape.
    yearly_level = 0.7 * annual[-1] + 0.3 * np.average(annual, axis=0, weights=weights)
    pooled_shape = (1 - credibility) * share + credibility * local_share
    return {
        "naive": np.repeat(train[-1:], 12, axis=0),
        "historical_median": np.repeat(np.median(train, axis=0)[None, :], 12, axis=0),
        "seasonal_naive": last,
        "annual_seasonal_median": np.median(year_blocks, axis=0),
        "weighted_seasonal_mean": avg,
        "weekday_seasonal": np.average(season_rate, axis=0, weights=weights)
        * weekdays(target_dates),
        "ets_additive": np.maximum(0, level + seasonal),
        "seasonal_arima_drift": np.maximum(0, last + arima_shift),
        "tsb": np.repeat((activity * positive_amount)[None, :], 12, axis=0),
        "partially_pooled_seasonality": pooled_shape * yearly_level,
    }


def score(actual, prediction):
    if actual.shape != prediction.shape or not actual.size:
        raise ValueError("A paired, nonempty cohort is required")
    if not (np.isfinite(actual).all() and np.isfinite(prediction).all()):
        raise ValueError("Nonfinite sale or forecast")
    if np.any(actual < 0) or np.any(prediction < 0):
        raise ValueError("Expected nonnegative gross sales")
    errors = prediction - actual
    abs_errors = np.abs(errors)
    total = float(actual.sum())
    zeros = int(np.sum(actual == 0))
    return {
        "unit": "USD",
        "observations": actual.size,
        "series": actual.shape[-1],
        "actual_usd": total,
        "forecast_usd": float(prediction.sum()),
        "absolute_error_usd": float(abs_errors.sum()),
        "zero_actuals": zeros,
        "mae": float(abs_errors.mean()),
        "rmse": float(np.sqrt(np.mean(errors * errors))),
        **forecast_metrics.percentage_errors(
            total, float(abs_errors.sum()), float(errors.sum())
        ),
        "mape_percent": 100 * float(np.mean(abs_errors / actual))
        if not zeros
        else None,
        "mape_reason": "ZeroActual" if zeros else None,
    }


def horizon_scores(actual, predictions):
    y_totals = np.cumsum(actual, axis=0)
    pred_totals = np.cumsum(predictions, axis=0)
    results = {"step": {}, "pooled_prefix": {}, "entity_cumulative": {}}
    for h in range(len(actual)):
        results["step"][h + 1] = score(actual[h : h + 1], predictions[h : h + 1])
        results["pooled_prefix"][h + 1] = score(actual[: h + 1], predictions[: h + 1])
        results["entity_cumulative"][h + 1] = score(
            y_totals[h : h + 1], pred_totals[h : h + 1]
        )
    return results


def frozen_cohorts(table, months, contract):
    minimum = contract["cohort"]["min_nonzero_months"]
    cohorts = {}
    for scope in SCOPES:
        data = panel_columns(table, scope, months)
        span = data.loc[
            contract["cohort"]["eligibility_from"] : contract["cohort"][
                "eligibility_through"
            ]
        ]
        keep = (span > 0).sum() >= minimum
        cohorts[scope] = data.columns if scope == "company" else data.columns[keep]
        if not len(cohorts[scope]):
            raise ValueError(f"No suitable IDs in {scope}")
    return cohorts


def coverage(full, cohort, company):
    return {
        "known_scope_cents": int(full.sum()),
        "cohort_cents": int(cohort.sum()),
        "company_cents": int(company.sum()),
        "percent_of_known_scope": 100 * float(cohort.sum() / full.sum()),
        "percent_of_company": 100 * float(cohort.sum() / company.sum()),
    }


def development_profile(cents, quantity, cohort):
    activity = (cents.to_numpy().reshape(5, 12, -1) > 0).any(axis=1)
    yearly = []
    ever = np.zeros(activity.shape[1], dtype=bool)
    previous = ever.copy()
    for index, current in enumerate(activity):
        yearly.append(
            {
                "year": int(cents.index[0][:4]) + index,
                "active_ids": int(current.sum()),
                "never_seen_before": int((current & ~ever).sum()),
                "reactivated": int((current & ever & ~previous).sum()),
                "lost_since_previous_year": int((previous & ~current).sum()),
                "loss_percent_of_previous_year": (
                    100 * np.sum(previous & ~current) / previous.sum()
                    if previous.any()
                    else None
                ),
                "new_percent_of_current_year": 100
                * np.sum(current & ~ever)
                / current.sum(),
            }
        )
        ever |= current
        previous = current
    amounts = cents[cohort].to_numpy(dtype=float)
    volume = quantity.reindex(columns=cohort, fill_value=0).to_numpy(dtype=float)
    price = np.divide(
        amounts / 100, volume, out=np.full_like(amounts, np.nan), where=volume > 0
    )
    calendar = amounts.reshape(5, 12, -1)
    mean = amounts.mean(axis=0)
    baseline_ss = np.sum((amounts - mean) ** 2, axis=0)
    calendar_ss = 5 * np.sum((calendar.mean(axis=0) - mean) ** 2, axis=0)
    total_by_entity = np.sort(amounts.sum(axis=0))
    top_n = max(1, int(np.ceil(0.1 * len(cohort))))
    return {
        "annual_series": yearly,
        "five_consecutive_active_years": int(activity.all(axis=0).sum()),
        "frozen_series": len(cohort),
        "frozen_zero_month_share_percent": 100 * float(np.mean(amounts == 0)),
        "frozen_median_monthly_quantity_cv": float(
            np.median(volume.std(axis=0) / volume.mean(axis=0))
        ),
        "frozen_median_weighted_unit_price_cv": float(
            np.median(np.nanstd(price, axis=0) / np.nanmean(price, axis=0))
        ),
        "frozen_median_fraction_variance_by_calendar_month": float(
            np.median(
                np.divide(
                    calendar_ss,
                    baseline_ss,
                    out=np.zeros_like(baseline_ss),
                    where=baseline_ss > 0,
                )
            )
        ),
        "frozen_top_10_percent_revenue_share": 100
        * float(total_by_entity[-top_n:].sum() / total_by_entity.sum()),
    }


def geometry(contract_path=CONTRACT):
    return {path.name: digest(path) for path in (*CODE, contract_path)}


def select_models(rolling, actual, policy):
    scores = {
        name: score(actual, np.vstack(values)) for name, values in rolling.items()
    }
    ref = policy["reference"]
    baseline = scores[ref]
    eligible = [
        name
        for name, values in scores.items()
        if name != ref
        and baseline["mae"] > 0
        and values["mae"]
        <= baseline["mae"] * (1 - policy["minimum_relative_mae_improvement"])
        and values["rmse"] <= baseline["rmse"]
    ]
    result = min(eligible, key=lambda name: (scores[name]["mae"], name), default=ref)
    return result, scores


def develop(directory, contract, contract_path=CONTRACT):
    start = perf_counter()
    reserved_export = f"iowa-{contract['test_year']}.zip"
    paths = {
        name: directory / name
        for name in (
            "development-monthly.csv",
            "development-source.json",
            "development-scores.json",
            "sealed-forecasts.npz",
            "seal.json",
            "test-opening.json",
            reserved_export,
        )
    }
    if any(
        paths[name].exists()
        for name in (
            "development-scores.json",
            "sealed-forecasts.npz",
            "seal.json",
            "test-opening.json",
            reserved_export,
        )
    ):
        raise FileExistsError("Development seal or reserved export already present")
    source = read_json(paths["development-source.json"])
    if source["monthly_panel_sha256"] != digest(paths["development-monthly.csv"]):
        raise ValueError("Monthly panel hash differs from the development receipt")
    table = pd.read_csv(paths["development-monthly.csv"], dtype={"entity": str})
    months = tuple(
        str(month)
        for month in pd.period_range(
            contract["training_from"], contract["development_through"], freq="M"
        )
    )
    if sorted(table.month.unique()) != list(months) or len(months) != 60:
        raise ValueError("Expected 60 development months")
    cohorts = frozen_cohorts(table, months, contract)
    company = panel_columns(table, "company", months).to_numpy()
    target_dates = tuple(f"{contract['test_year']}-{i + 1:02d}" for i in range(12))
    arrays, report, chosen = {}, {}, {}
    for scope, ids in cohorts.items():
        full = panel_columns(table, scope, months)
        qty = panel_columns(table, scope, months, "quantity")
        cents = full[ids].to_numpy()
        values = cents / 100
        forecasts_by_model = {name: [] for name in contract["selection"]["candidates"]}
        validation, validation_actuals = {}, []
        for cutoff in contract["validation_ends"]:
            target = slice(cutoff, cutoff + 12)
            actual = values[target]
            validation_actuals.append(actual)
            predictions = model_predictions(
                values[:cutoff], months[:cutoff], months[target]
            )
            validation[str(cutoff)] = {
                "scope_coverage": coverage(
                    full.to_numpy()[target], cents[target], company[target]
                ),
                "models": {
                    name: horizon_scores(actual, value)
                    for name, value in predictions.items()
                },
            }
            for name, value in predictions.items():
                forecasts_by_model[name].append(value)
        selected, pooled = select_models(
            forecasts_by_model, np.vstack(validation_actuals), contract["selection"]
        )
        chosen[scope] = selected

        common = contract["controlled_development_end"]
        common_actual = values[common : common + 12]
        controlled = {}
        arrays[f"{scope}.ids"] = ids.to_numpy(dtype=str)
        for width in contract["controlled_history_months"]:
            fit_start = perf_counter()
            if width <= common:
                results = model_predictions(
                    values[common - width : common],
                    months[common - width : common],
                    months[common:],
                )
                controlled[str(width)] = {
                    "fit_seconds": round(perf_counter() - fit_start, 6),
                    "selected_method": horizon_scores(common_actual, results[selected]),
                    "weighted_seasonal_mean": horizon_scores(
                        common_actual, results["weighted_seasonal_mean"]
                    ),
                }
            fit_start = perf_counter()
            final = model_predictions(values[-width:], months[-width:], target_dates)
            arrays[f"{scope}.history_{width}"] = final[selected]
            arrays[f"{scope}.weighted_{width}"] = final["weighted_seasonal_mean"]
            controlled.setdefault(str(width), {})["sealed_fit_seconds"] = round(
                perf_counter() - fit_start, 6
            )
        arrays[f"{scope}.seasonal_naive"] = values[-12:]
        report[scope] = {
            "development_profile": development_profile(full, qty, ids),
            "validation": validation,
            "validation_pooled_scores": pooled,
            "preselected_method": selected,
            f"common_{months[-1][:4]}_history_experiment": controlled,
        }
        print(f"{scope}: {len(ids)} frozen IDs, {selected}", flush=True)

    with paths["sealed-forecasts.npz"].open("xb") as stream:
        np.savez_compressed(stream, **arrays)
    write_json(
        paths["development-scores.json"],
        {
            "classification": f"{months[0][:4]}_{months[-1][:4]}_development_only",
            "elapsed_seconds": round(perf_counter() - start, 3),
            "scopes": report,
        },
    )
    seal = {
        "frozen_at_utc": datetime.now(UTC).isoformat(),
        "target_months": target_dates,
        "selected_methods": chosen,
        "input_and_scoring_code_sha256": geometry(contract_path),
        "evidence_sha256": {
            name: digest(paths[name])
            for name in (
                "development-source.json",
                "development-scores.json",
                "sealed-forecasts.npz",
            )
        },
    }
    write_json(paths["seal.json"], seal)


def worst_and_best(result):
    month_scores = {n: value["wape_percent"] for n, value in result["step"].items()}
    return {
        "best_step": min(month_scores, key=month_scores.get),
        "worst_step": max(month_scores, key=month_scores.get),
    }


def test(directory, contract, contract_path=CONTRACT):
    start = perf_counter()
    seal_path = directory / "seal.json"
    result = directory / "test-scores.json"
    receipt = directory / "test-opening.json"
    if receipt.exists() or result.exists():
        raise FileExistsError("The reserved test has already been opened")
    seal = read_json(seal_path)
    if geometry(contract_path) != seal["input_and_scoring_code_sha256"]:
        raise ValueError("Forecast or scoring code changed after development")
    for name, expected in seal["evidence_sha256"].items():
        if digest(directory / name) != expected:
            raise ValueError(f"Frozen evidence changed: {name}")
    path = directory / f"iowa-{contract['test_year']}.zip"
    if not path.is_file():
        raise FileNotFoundError(path)
    write_json(
        receipt,
        {
            "opened_at_utc": datetime.now(UTC).isoformat(),
            "seal_sha256": digest(seal_path),
            "reserved_export": path.name,
        },
    )
    gross, quality, _ = normalized(path, contract["test_year"])
    table = aggregate(gross)
    months = seal["target_months"]
    if sorted(table.month.unique()) != months:
        raise ValueError("Reserved export does not have all twelve expected months")
    company = panel_columns(table, "company", months).to_numpy()
    output = {}
    with np.load(directory / "sealed-forecasts.npz", allow_pickle=False) as archive:
        for scope in SCOPES:
            ids = archive[f"{scope}.ids"]
            full = panel_columns(table, scope, months)
            cents = full.reindex(columns=ids, fill_value=0).to_numpy()
            actual = cents / 100
            history = {}
            for width in contract["controlled_history_months"]:
                history[width] = {
                    "selected_method": horizon_scores(
                        actual, archive[f"{scope}.history_{width}"]
                    ),
                    "weighted_seasonal_mean": horizon_scores(
                        actual, archive[f"{scope}.weighted_{width}"]
                    ),
                }
            main = history[60]["selected_method"]
            baseline = horizon_scores(actual, archive[f"{scope}.seasonal_naive"])
            overall = main["pooled_prefix"][12]
            targets = contract["step_wape_max_percent"][scope]
            output[scope] = {
                "method_chosen_before_test": seal["selected_methods"][scope],
                "scope_coverage": coverage(full.to_numpy(), cents, company),
                "step_coverage_percent_of_company": (
                    100 * cents.sum(axis=1) / company[:, 0]
                ).tolist(),
                "selected_60_month_method": main,
                "seasonal_naive": baseline,
                "controlled_same_actuals_history_experiment": history,
                **worst_and_best(main),
                "realistic_target_met": overall["wape_percent"]
                < contract["realistic_wape_percent"][scope],
                "stretch_target_met": overall["wape_percent"]
                < contract["stretch_wape_percent"][scope],
                "step_targets_met": [
                    row["wape_percent"] <= threshold
                    for row, threshold in zip(
                        main["step"].values(), targets, strict=True
                    )
                ],
            }
    write_json(
        result,
        {
            "classification": f"single_open_project_holdout_{contract['test_year']}",
            "target_months": months,
            "seal_sha256": digest(seal_path),
            "test_export_sha256": digest(path),
            "test_export_bytes": path.stat().st_size,
            "quality": quality,
            "elapsed_seconds": round(perf_counter() - start, 3),
            "scopes": output,
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("develop", "test"))
    parser.add_argument("directory", type=Path)
    parser.add_argument("--contract", type=Path, default=CONTRACT)
    args = parser.parse_args()
    contract = read_json(args.contract)
    (develop if args.stage == "develop" else test)(
        args.directory, contract, args.contract
    )


if __name__ == "__main__":
    main()
