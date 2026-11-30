"""Development-only interval, portfolio-entry and conditional scenario diagnostics."""

import argparse
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from iowa_history_experiment import SCOPES, horizon_scores, read_json
from iowa_history_source import digest, normalized, write_json
from iowa_phase_five import CONTRACT, LATE, fold, matrix, source_panel
from iowa_phase_five_holdout import load_forecasts


def residuals(actual, point):
    scale = np.maximum(point.mean(axis=0), 1)
    return np.abs(actual - point) / scale


def interval(point, research_errors, probability):
    scale = np.maximum(point.mean(axis=0), 1)
    width = np.empty_like(point)
    for start in (0, 6):
        group = slice(start, start + 6)
        samples = np.concatenate([errors[group].ravel() for errors in research_errors])
        width[group] = np.quantile(samples, probability, method="higher") * scale
    return np.maximum(point - width, 0), point + width


def interval_metrics(actual, low, high):
    contained = (actual >= low) & (actual <= high)
    return {"coverage_percent": float(100 * contained.mean()), "n": actual.size,
            "mean_width_usd": float((high - low).mean()),
            "monthly_coverage_percent": (100 * contained.mean(axis=1)).tolist()}


def portfolio_entry(data, scope, origin, target):
    previous_start = str(pd.Period(origin) - 12)
    preceding = pd.period_range(previous_start, periods=12, freq="M").astype(str).tolist()
    past = data.loc[data.scope.eq(scope) & data.month.lt(origin) & data.cents.gt(0)]
    before_preceding = set(past.loc[past.month.lt(previous_start), "entity"])
    future = data.loc[data.scope.eq(scope) & data.month.isin(target)]
    previous_new = past.loc[past.month.ge(previous_start) & ~past.entity.isin(before_preceding)]
    target_new = future.loc[~future.entity.isin(set(past.entity))]
    realized = target_new.groupby("month").cents.sum().reindex(target, fill_value=0).to_numpy()[:, None] / 100
    predicted = previous_new.groupby("month").cents.sum().reindex(preceding, fill_value=0).to_numpy()[:, None] / 100
    return {"new_ids": int(target_new.entity.nunique()), "previous_new_ids": int(previous_new.entity.nunique()),
            "scores": horizon_scores(realized, predicted)}


def scenarios(out, selected, frozen):
    settings_path = Path(__file__).resolve().parents[1] / "docs/contracts/iowa-phase-five-scenarios.json"
    settings = read_json(settings_path)
    geography, _, _ = normalized(LATE / "iowa-2023.zip", 2023)
    area = geography.county_fips_code.isin(settings["regional_county_fips"])
    arrays, output = {}, {}
    for scope in SCOPES:
        ids, candidates = frozen[scope]["primary"]
        point = candidates[selected[scope]]
        if scope == "company":
            share = np.array([geography.loc[area, "cents"].sum() / geography.cents.sum()])
        elif scope == "region":
            share = np.isin(ids, settings["regional_county_fips"]).astype(float)
        else:
            field = "item_no" if scope == "product" else "store_no"
            full = geography.groupby(field).cents.sum()
            local = geography.loc[area].groupby(field).cents.sum()
            share = (local / full).reindex(ids).fillna(0).to_numpy()
        arrays[f"{scope}.ids"] = ids
        output[scope] = {}
        for name, definition in settings["scenarios"].items():
            months = np.isin(np.arange(1, 13), definition["steps"])[:, None]
            exposure = share if definition["region_only"] else np.ones(len(ids))
            multiplier = (1 + definition["quantity_change"]) * (1 + definition["unit_value_change"])
            estimate = point * (1 + months * exposure * (multiplier - 1))
            arrays[f"{scope}.{name}"] = estimate
            output[scope][name] = {"monthly_usd": estimate.sum(axis=1).tolist(),
                                   "annual_usd": float(estimate.sum()),
                                   "change_usd": float(estimate.sum() - point.sum())}
    archive = out / "scenarios-2024.npz"
    with archive.open("xb") as stream:
        np.savez_compressed(stream, **arrays)
    write_json(out / "scenarios-2024.json", {"settings_sha256": digest(settings_path),
                                            "reference_sales_sha256": digest(LATE / "iowa-2023.zip"),
                                            "forecasts_sha256": digest(out / "forecasts-2024.npz"),
                                            "scenarios_sha256": digest(archive), "scopes": output})


def run(out):
    spec = read_json(CONTRACT)
    selection = read_json(out / "development-summary.json")["selected"]
    data, _ = source_panel(out)
    errors = {scope: [] for scope in SCOPES}
    report, entry = {}, {}
    probabilities = (0.8, 0.95)
    for origin in spec["development"]["calendar_year_origin_subset"]:
        target, forecast_set, _ = fold(data, spec, origin, out)
        test = data.loc[data.month.isin(target)]
        report[origin] = {}
        for scope in SCOPES:
            ids, candidates = forecast_set[scope]["primary"]
            point = candidates[selection[scope]]
            actual = matrix(test, scope, "cents", target).reindex(columns=ids, fill_value=0).to_numpy() / 100
            if errors[scope]:
                report[origin][scope] = {str(probability): interval_metrics(actual, *interval(point, errors[scope], probability))
                                         for probability in probabilities}
            errors[scope].append(residuals(actual, point))
        entry[origin] = {scope: portfolio_entry(data, scope, origin, target) for scope in ("product", "customer")}
    frozen = load_forecasts(out / "forecasts-2024.npz")
    bounds = {}
    for scope in SCOPES:
        ids, candidates = frozen[scope]["primary"]
        bounds[f"{scope}.ids"] = ids
        for probability in probabilities:
            low, high = interval(candidates[selection[scope]], errors[scope], probability)
            bounds[f"{scope}.{probability}.lower"] = low
            bounds[f"{scope}.{probability}.upper"] = high
    archive = out / "intervals-2024.npz"
    with archive.open("xb") as stream:
        np.savez_compressed(stream, **bounds)
    write_json(out / "intervals-development.json", {"created_at_utc": datetime.now(UTC).isoformat(),
        "method": "Absolute normalized residual quantiles by scope and steps 1–6 and 7–12. Nonoverlapping January origins only.",
        "coverage": report, "forecast_bounds_sha256": digest(archive), "code_sha256": digest(Path(__file__)),
        "phase_five_2024_seal_sha256": digest(out / "seal-2024.json")})
    write_json(out / "portfolio-entry-development.json", entry)
    scenarios(out, selection, frozen)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    run(parser.parse_args().directory.resolve())


if __name__ == "__main__":
    main()
