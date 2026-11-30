"""Run fixed-origin Iowa development and seal forecasts without reading a holdout."""

import argparse
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar

from iowa_history_experiment import SCOPES, horizon_scores, read_json, score
from iowa_history_source import aggregate, digest, normalized, write_json
from iowa_phase_five_models import pooled_boost, ridge_adjustment

ROOT = Path(__file__).resolve().parents[1]
EVALUATIONS = ROOT / "artifacts/evaluations"
CONTRACT = ROOT / "docs/contracts/iowa-phase-five-v1.json"
PREVIOUS_CONTRACT = ROOT / "docs/contracts/iowa-long-history-v1.json"
EARLY = EVALUATIONS / "iowa-earlier-history"
LATE = EVALUATIONS / "iowa-long-history"
BRIDGE_SHA256 = "63e659603a8cd5e02735ff06d4cfe3f1af844588dfd76f9087b4c7390c4d4cb4"
EXTERNAL_SERIES = ("CPIAUCNS", "CUUR0000SAF116", "IAUR", "MCOILWTICO", "USEPUNEWSINDXM")


def source_panel(out):
    bridge = EARLY / "iowa-2018.zip"
    if digest(bridge) != BRIDGE_SHA256:
        raise ValueError("2018 training bridge does not match the consumed test archive")
    cache = out / "training-2018-monthly.csv"
    receipt = out / "training-2018-bridge.json"
    if not cache.exists() and not receipt.exists():
        gross, quality, _ = normalized(bridge, 2018)
        aggregate(gross).to_csv(cache, index=False, mode="x")
        write_json(receipt, {"archive_sha256": BRIDGE_SHA256, "raw_rows": quality["export_rows"],
                             "panel_sha256": digest(cache), "role": "training_only"})
    info = read_json(receipt)
    if info["panel_sha256"] != digest(cache) or info["raw_rows"] != 2355558:
        raise ValueError("2018 training bridge is incomplete or changed")
    files = [EARLY / "development-monthly.csv", cache, LATE / "development-monthly.csv"]
    columns = {"entity": str, "month": str, "scope": str, "cents": "int64", "quantity": "int64"}
    table = pd.concat([pd.read_csv(path, dtype=columns) for path in files], ignore_index=True)
    expected = pd.period_range("2013-01", "2023-12", freq="M").astype(str).tolist()
    if sorted(table.month.unique()) != expected or table.duplicated(["scope", "month", "entity"]).any():
        raise ValueError("Expected one chronological panel per scope and entity from 2013 to 2023")
    return table, {str(path.relative_to(ROOT)): digest(path) for path in [*files, receipt]}


def matrix(table, scope, field, months):
    rows = table.loc[table.scope.eq(scope), ["entity", "month", field]]
    return rows.pivot(index="month", columns="entity", values=field).reindex(months, fill_value=0).fillna(0)


def ordering_days(months, origin):
    calendar = USFederalHolidayCalendar().holidays(
        start=f"{months[0]}-01", end=str(pd.Period(months[-1]).end_time.date()), return_name=True,
    )
    include = calendar != "Juneteenth National Independence Day"
    if origin >= "2021-07":
        include = np.ones(len(calendar), dtype=bool)
    holidays = calendar.index[include].to_numpy(dtype="datetime64[D]")
    starts = np.asarray(months, dtype="datetime64[M]")
    return np.busday_count(starts.astype("datetime64[D]"),
                           (starts + np.timedelta64(1, "M")).astype("datetime64[D]"), holidays=holidays)


def vintage(out, origin, series):
    cutoff = (pd.Period(origin).start_time - pd.Timedelta(days=1)).date().isoformat()
    path = out / "sources/alfred" / f"{series}-{cutoff}.csv"
    values = pd.read_csv(path, index_col="observation_date", na_values=".")
    expected_column = f"{series}_{cutoff.replace('-', '')}"
    if values.columns.tolist() != [expected_column]:
        raise ValueError(f"Unexpected ALFRED vintage in {path.name}")
    values = values[expected_column].dropna()
    values.index = pd.PeriodIndex(values.index, freq="M")
    if values.index.has_duplicates or values.index.max() >= pd.Period(origin) or not np.isfinite(values).all():
        raise ValueError(f"Invalid observations in {path.name}")
    return values, {"series": series, "vintage_as_of": cutoff, "last_observation": str(values.index.max()),
                    "source_url": f"https://alfred.stlouisfed.org/graph/alfredgraph.csv?id={series}&vintage_date={cutoff}",
                    "file": str(path.relative_to(ROOT)), "sha256": digest(path)}


def inflation_path(months, values):
    requested = pd.PeriodIndex(months, freq="M")
    last = values.index.max()
    index = float(values.loc[last])
    if (values <= 0).any():
        raise ValueError("Nonpositive CPI index")
    monthly_growth = np.log(index / float(values.loc[last - 12])) / 12
    past = requested <= last
    result = np.empty(len(months))
    result[past] = values.loc[requested[past]].to_numpy() / index
    result[~past] = np.exp(monthly_growth * (requested[~past].asi8 - last.ordinal))
    return result


def macro_series(months, snapshots):
    periods = pd.PeriodIndex(months, freq="M")
    paths = []
    for index, name in enumerate(EXTERNAL_SERIES[2:]):
        values = snapshots[name].reindex(periods).ffill().to_numpy()
        if not np.isfinite(values).all() or (index and np.any(values <= 0)):
            raise ValueError(f"Missing or unusable monthly data in {name}")
        paths.append(np.log(values) if index else values)
    return np.stack(paths, axis=1)


def mean_season(train):
    blocks = train.reshape(-1, 12, train.shape[1])
    weights = 2.0 ** (-np.arange(len(blocks) - 1, -1, -1) / 2)
    return np.average(blocks, axis=0, weights=weights)


def level_forecast(train, exposure, price, trend=False):
    adjusted = train / price[:-12, None]
    rates = adjusted / exposure[:-12, None]
    blocks = rates.reshape(-1, 12, train.shape[1])
    shares = np.divide(blocks, blocks.sum(axis=1, keepdims=True), out=np.zeros_like(blocks),
                       where=blocks.sum(axis=1, keepdims=True) > 0)
    shape = mean_season(shares.reshape(rates.shape)) * exposure[-12:, None]
    shape = np.divide(shape, shape.sum(axis=0), out=np.zeros_like(shape), where=shape.sum(axis=0) > 0)
    level = adjusted[-12:].sum(axis=0)
    if trend and len(blocks) > 1:
        annual = adjusted.reshape(blocks.shape).sum(axis=1)
        recent, earlier = annual[1:].sum(axis=1), annual[:-1].sum(axis=1)
        slope = np.median(np.log(recent / earlier))
        level = level * np.exp(0.5 * np.clip(slope, -0.2, 0.2))
    return shape * level * price[-12:, None]


def forecasts(train, quantity, days, cpi, beverage_cpi, factors, boost):
    ones = np.ones_like(days)
    unit_value = np.divide(train.sum(axis=0), quantity.sum(axis=0), out=np.zeros(train.shape[1]),
                           where=quantity.sum(axis=0) > 0)
    recent_value = np.divide(train[-12:].sum(axis=0), quantity[-12:].sum(axis=0), out=unit_value.copy(),
                             where=quantity[-12:].sum(axis=0) > 0)
    predictions = {
        "seasonal_naive": train[-12:],
        "weighted_nominal": mean_season(train),
        "level": level_forecast(train, ones, ones),
        "calendar": level_forecast(train, days, ones),
        "cpi": level_forecast(train, ones, cpi),
        "beverage_cpi": level_forecast(train, ones, beverage_cpi),
        "calendar_cpi": level_forecast(train, days, cpi),
        "damped_real_level_trend": level_forecast(train, days, cpi, trend=True),
        "quantity_price": level_forecast(quantity, days, ones) * recent_value,
    }
    if len(train) > 12:
        foundation = predictions["calendar_cpi"]
        predictions.update({
            "ridge_economy": foundation * ridge_adjustment(train, days, cpi, factors[:, :2]),
            "ridge_policy": foundation * ridge_adjustment(train, days, cpi, factors[:, 2:]),
            "ridge_all": foundation * ridge_adjustment(train, days, cpi, factors),
            "ridge_no_calendar": predictions["cpi"] * ridge_adjustment(train, ones, cpi, factors),
            "ridge_no_cpi": predictions["calendar"] * ridge_adjustment(train, days, ones, factors),
        })
    if boost:
        predictions["pooled_boost_sales"] = pooled_boost(train, quantity, days, False)
        predictions["pooled_boost_calendar"] = pooled_boost(train, quantity, days, True)
    return predictions


def assess(actual, forecast, thresholds):
    report = horizon_scores(actual, forecast)
    errors = [row["wape_percent"] for row in report["step"].values()]
    valid = [(index + 1, error) for index, error in enumerate(errors) if error is not None]
    report.update({"best_step": min(valid, key=lambda row: row[1])[0],
                   "worst_step": max(valid, key=lambda row: row[1])[0],
                   "step_wape_sd": float(np.std([error for _, error in valid])),
                   "steps_meeting_threshold": sum(error <= thresholds[index - 1] for index, error in valid)})
    return report


def yearly_diagnostics(table):
    company = table.loc[table.scope.eq("company")].copy()
    company["year"] = company.month.str[:4]
    years = company.groupby("year")[["quantity", "cents"]].sum().drop(index="2018")
    output = {}
    for year, row in years.iterrows():
        output[year] = {"nominal_usd": int(row.cents) / 100, "bottles": int(row.quantity),
                        "usd_per_bottle": row.cents / (100 * row.quantity)}
    return output


def select(pairs):
    pooled = {arm: score(np.concatenate([actual.ravel() for actual, _ in runs])[:, None],
                         np.concatenate([forecast.ravel() for _, forecast in runs])[:, None])
              for arm, runs in pairs.items()}
    ref = pooled["12/seasonal_naive"]
    eligible = [arm for arm, metrics in pooled.items()
                if metrics["mae"] <= 0.95 * ref["mae"] and metrics["rmse"] <= ref["rmse"]]
    chosen = min(eligible, key=lambda arm: (pooled[arm]["mae"], arm)) if eligible else "12/seasonal_naive"
    return chosen, pooled


def fold(table, spec, origin, out, previous_ids=None):
    development = spec["development"]
    widths = spec["controlled_design"]["history_months"]
    prior = pd.Period(origin) - 1
    start = max(pd.Period(development["sales_start"]), prior - 119)
    history = pd.period_range(start, prior, freq="M").astype(str).tolist()
    target = pd.period_range(origin, periods=12, freq="M").astype(str).tolist()
    all_months = history + target
    sources, snapshots = {}, {}
    for series in EXTERNAL_SERIES:
        snapshots[series], sources[series] = vintage(out, origin, series)
    path = inflation_path(all_months, snapshots["CPIAUCNS"])
    beverage_path = inflation_path(all_months, snapshots["CUUR0000SAF116"])
    factors = macro_series(all_months, snapshots)
    days = ordering_days(all_months, origin)
    past = table.loc[table.month.lt(origin)]
    scope_forecasts, training = {}, {}
    for scope in SCOPES:
        nominal = matrix(past, scope, "cents", history) / 100.0
        quantity = matrix(past, scope, "quantity", history)
        recent = nominal.tail(12)
        active = (recent > 0).sum(axis=0)
        ids = recent.columns[active >= 6] if scope != "company" else recent.columns
        extended = recent.columns[active > 0]
        cohorts = {"primary": ids, "extended": extended}
        if previous_ids is not None:
            cohorts["phase_four"] = pd.Index(previous_ids[scope])
        scope_forecasts[scope] = {}
        for cohort, labels in cohorts.items():
            y = nominal.reindex(columns=labels, fill_value=0).to_numpy()
            q = quantity.reindex(columns=labels, fill_value=0).to_numpy()
            predictions = {}
            for width in widths + spec["controlled_design"]["longer_history_sensitivity_months"]:
                if width > len(history):
                    continue
                if cohort == "extended" and width not in (12, 60):
                    continue
                context = slice(-width - 12, None)
                boost = width == 60 and cohort == "primary"
                candidates = forecasts(y[-width:], q[-width:], days[context], path[context],
                                       beverage_path[context], factors[context], boost)
                for arm, forecast in candidates.items():
                    if arm == "seasonal_naive" and width != 12:
                        continue
                    predictions[f"{width}/{arm}"] = forecast
            scope_forecasts[scope][cohort] = labels.to_numpy(dtype=str), predictions
        training[scope] = {"primary_series": len(ids), "extended_series": len(extended)}
    return target, scope_forecasts, {"sources": sources, "cohorts": training}


def score_fold(actual_table, target, forecast_set, spec, pairs=None):
    thresholds = read_json(PREVIOUS_CONTRACT)["step_wape_max_percent"]
    company = matrix(actual_table, "company", "cents", target).to_numpy().sum(axis=1) / 100
    if np.any(company <= 0):
        raise ValueError("At least one target month has no positive company sales")
    result = {}
    for scope, cohorts in forecast_set.items():
        whole = matrix(actual_table, scope, "cents", target) / 100
        result[scope] = {}
        for cohort, (ids, forecasts_by_arm) in cohorts.items():
            actual = whole.reindex(columns=ids, fill_value=0).to_numpy()
            result[scope][cohort] = {"series": len(ids),
                                     "coverage_percent_of_company": float(100 * actual.sum() / company.sum()),
                                     "monthly_coverage_percent_of_company": (100 * actual.sum(axis=1) / company).tolist(),
                                     "known_scope_coverage_percent": float(100 * actual.sum() / whole.to_numpy().sum()),
                                     "arms": {}}
            for arm, prediction in forecasts_by_arm.items():
                metrics = assess(actual, prediction, thresholds[scope])
                result[scope][cohort]["arms"][arm] = metrics
                if pairs is not None and cohort == "primary" and int(arm.split("/")[0]) <= 60:
                    pairs[scope].setdefault(arm, []).append((actual, prediction))
    return result


def develop(out):
    start = perf_counter()
    spec = read_json(CONTRACT)
    data, inputs = source_panel(out)
    pairs = {scope: {} for scope in SCOPES}
    results = {}
    for origin in spec["development"]["rolling_origins"]:
        target, prediction, inputs_at_origin = fold(data, spec, origin, out)
        actual = data.loc[data.month.isin(target)]
        results[origin] = {"target_months": target, "inputs": inputs_at_origin,
                           "scopes": score_fold(actual, target, prediction, spec, pairs)}
    choices = {scope: select(candidates) for scope, candidates in pairs.items()}
    summary = {"selected": {scope: choice for scope, (choice, _) in choices.items()},
               "pooled_primary": {scope: metrics for scope, (_, metrics) in choices.items()},
               "annual_quantity_value": yearly_diagnostics(data), "inputs_sha256": inputs,
               "development_seconds": round(perf_counter() - start, 3)}
    write_json(out / "development-scores.json", results)
    write_json(out / "development-summary.json", summary)


def seal(out, year):
    spec = read_json(CONTRACT)
    table, inputs = source_panel(out)
    summary = read_json(out / "development-summary.json")
    if inputs != summary["inputs_sha256"]:
        raise ValueError("Training data differs from development data")
    original = LATE / "sealed-forecasts.npz"
    old_seal = read_json(LATE / "seal.json")
    if digest(original) != old_seal["evidence_sha256"][original.name]:
        raise ValueError("Previous forecasts differ from their seal")
    previous = None
    if year == "2024":
        with np.load(original, allow_pickle=False) as preexisting:
            previous = {scope: preexisting[f"{scope}.ids"] for scope in SCOPES}
    else:
        prior_lock = out / "seal-2024.json"
        prior_opening = out / "opening-2024.json"
        current = read_json(prior_opening)
        if current["seal_sha256"] != digest(prior_lock):
            raise ValueError("The 2024 opening receipt and forecast seal disagree")
        for relative, expected in read_json(prior_lock)["sha256"].items():
            if digest(ROOT / relative) != expected:
                raise ValueError(f"Changed 2024 sealed methodology: {relative}")
        training = out / "training-2024-monthly.csv"
        table = pd.concat([table, pd.read_csv(training, dtype={"entity": str, "month": str})], ignore_index=True)
        for file in (prior_lock, prior_opening, training, out / "prior-access-2025.json"):
            inputs[str(file.relative_to(ROOT))] = digest(file)
    months, forecasts_by_scope, sources = fold(table, spec, f"{year}-01", out, previous)
    arrays = {}
    for scope, cohorts in forecasts_by_scope.items():
        for cohort, (ids, candidates) in cohorts.items():
            arrays[f"{scope}.{cohort}.ids"] = ids
            for arm, prediction in candidates.items():
                arrays[f"{scope}.{cohort}.{arm}"] = prediction
    archive = out / f"forecasts-{year}.npz"
    with archive.open("xb") as stream:
        np.savez_compressed(stream, **arrays)
    development = read_json(out / "development-scores.json")
    snapshots = [item for row in development.values() for item in row["inputs"]["sources"].values()]
    snapshots.extend(sources["sources"].values())
    files = [archive, out / "development-summary.json", out / "development-scores.json", CONTRACT,
             PREVIOUS_CONTRACT, Path(__file__), Path(__file__).with_name("iowa_history_experiment.py"),
             Path(__file__).with_name("iowa_history_source.py"), ROOT / "backend/app/forecast_metrics.py",
             Path(__file__).with_name("iowa_phase_five_holdout.py"), Path(__file__).with_name("iowa_phase_five_models.py"),
             Path(__file__).with_name("fetch_iowa_phase_five.ps1"),
             out / "sources/iowa" / f"{spec['holdouts'][year]['dataset_id']}-catalog.html",
             LATE / "seal.json", original]
    evidence = {str(file.relative_to(ROOT)): digest(file) for file in files}
    for snapshot in snapshots:
        if digest(ROOT / snapshot["file"]) != snapshot["sha256"]:
            raise ValueError("An ALFRED vintage changed after forecasting")
        evidence[snapshot["file"]] = snapshot["sha256"]
    write_json(out / f"seal-{year}.json", {"frozen_at_utc": datetime.now(UTC).isoformat(), "months": months,
                                       "selected_on_development": summary["selected"], "inputs": sources,
                                       "sha256": inputs | evidence})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("develop", "seal"))
    parser.add_argument("directory", type=Path)
    parser.add_argument("--year", choices=("2024", "2025"), default="2024")
    args = parser.parse_args()
    out = args.directory.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if args.action == "develop":
        develop(out)
    else:
        seal(out, args.year)


if __name__ == "__main__":
    main()
