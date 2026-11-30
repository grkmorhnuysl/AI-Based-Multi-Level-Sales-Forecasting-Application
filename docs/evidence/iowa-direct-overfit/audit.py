"""Instrument fixed-origin Iowa methods using only the monthly development archive."""

from __future__ import annotations

import hashlib
import json
import math
import platform
import sys
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter

import catboost
import numpy as np
import pandas as pd
from catboost import CatBoostRegressor, Pool

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
EVALUATIONS = OUT.parent
PHASE = EVALUATIONS / "phase-five"
SCOPE_CODE = ROOT / "scripts"
sys.path.insert(0, str(SCOPE_CODE))
from iowa_phase_five import inflation_path, level_forecast, matrix, mean_season, ordering_days, vintage
from iowa_phase_five_models import pooled_boost

SCOPES = ("region", "product", "customer")
REFERENCE = "reference"


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def relative(path):
    return path.relative_to(ROOT).as_posix()


def source_data(years):
    paths = [
        EVALUATIONS / "iowa-earlier-history" / "development-monthly.csv",
        PHASE / "training-2018-monthly.csv",
        EVALUATIONS / "iowa-long-history" / "development-monthly.csv",
    ]
    summary_path = PHASE / "development-summary.json"
    summary = load(summary_path)
    expected = {name.replace(chr(92), "/"): sha for name, sha in summary["inputs_sha256"].items()}
    receipt = PHASE / "training-2018-bridge.json"
    assert load(receipt)["role"] == "training_only"
    files = {relative(p): digest(p) for p in [*paths, receipt]}
    if any(expected[key] != sha for key, sha in files.items()):
        raise ValueError("Monthly development inputs differ from Phase 5 provenance")
    catalog = ROOT / "docs/reproducibility/datasets.json"
    pins = {row["path"]: row.get("sha256") for row in load(catalog)["files"]}
    for year in years:
        path = PHASE / "sources/alfred" / f"CPIAUCNS-{year - 1}-12-31.csv"
        files[relative(path)] = digest(path)
        if pins.get(relative(path)) != files[relative(path)]:
            raise ValueError(f"Unexpected ALFRED snapshot checksum for {year}")
    for path in (
        summary_path, catalog, ROOT / "docs/contracts/iowa-phase-five-v1.json",
        ROOT / "docs/reproducibility/requirements-research.lock.txt",
        SCOPE_CODE / "iowa_phase_five.py", SCOPE_CODE / "iowa_phase_five_models.py",
        OUT / "protocol.json", Path(__file__).resolve(),
    ):
        files[relative(path)] = digest(path)
    cols = {"entity": str, "month": str, "scope": str, "cents": "int64", "quantity": "int64"}
    panel = pd.concat([pd.read_csv(path, dtype=cols) for path in paths], ignore_index=True)
    expected_months = pd.period_range("2013-01", "2023-12", freq="M").astype(str).tolist()
    if sorted(panel.month.unique()) != expected_months:
        raise ValueError("The monthly panel must end in December 2023")
    if panel.duplicated(["scope", "entity", "month"]).any():
        raise ValueError("Unexpected duplicate monthly key")
    if set(summary["selected"]) != {"company", *SCOPES}:
        raise ValueError("Expected the four Phase 5 methods")
    return panel, files, summary["selected"]


def usd_metrics(actual, prediction):
    error = prediction - actual
    n = int(error.size)
    absolute = float(np.abs(error).sum())
    sse = float(np.square(error).sum())
    signed = float(error.sum())
    revenue = float(actual.sum())
    return {
        "n": n,
        "actual_usd": revenue,
        "absolute_error_usd": absolute,
        "sse_usd2": sse,
        "signed_error_usd": signed,
        "mae_usd": absolute / n,
        "rmse_usd": math.sqrt(sse / n),
        "wape_percent": 100 * absolute / revenue,
        "bias_percent": 100 * signed / revenue,
    }


def features(y, quantity, previous_days, target_days, calendar):
    """Study instrumentation of the unmodified production feature map."""
    scale = y.mean(axis=0)
    denominator = np.where(scale > 0, scale, 1)
    statics = np.stack([
        np.log1p(scale),
        (y > 0).mean(axis=0),
        y[-3:].mean(axis=0) / denominator,
        np.log1p(y.sum(axis=0) / np.maximum(quantity.sum(axis=0), 1)),
    ], axis=1)
    fields = [
        np.clip(y / denominator, 0, 20).ravel()[:, None],
        np.tile(statics, (12, 1)),
        np.repeat(np.arange(12), len(scale))[:, None],
    ]
    if calendar:
        fields.append(np.repeat(target_days / previous_days, len(scale))[:, None])
    return np.column_stack(fields), np.tile(scale, 12)


@dataclass(frozen=True)
class Rows:
    x: np.ndarray
    scale: np.ndarray
    actual: np.ndarray

    @classmethod
    def window(cls, y, q, days, block_end, target, calendar):
        previous = slice(block_end - 12, block_end)
        x, scale = features(
            y[previous], q[previous], days[previous], days[block_end:block_end + 12], calendar
        )
        mask = scale > 0
        return cls(x[mask], scale[mask], target.ravel()[mask])

    @classmethod
    def concatenate(cls, blocks):
        return cls(*(np.concatenate([getattr(row, field) for row in blocks])
                     for field in ("x", "scale", "actual")))

    def pool(self, target_mode, divisor=None):
        normalized = np.minimum(self.actual / self.scale, 20)
        label = normalized if target_mode == "normalized" else normalized * self.scale
        weights = np.sqrt(self.scale)
        if target_mode == "nominal_equivalent_weights":
            weights = 1 / weights
        if divisor is None:
            divisor = float(weights.mean())
        return Pool(self.x, label=label, weight=weights / divisor), divisor

    def score(self, prediction, target_mode):
        dollar_prediction = prediction * self.scale if target_mode == "normalized" else prediction
        return usd_metrics(self.actual, dollar_prediction.clip(min=0))


def fit(train_rows, validation_rows, depth, l2, iterations, config, target_mode="normalized",
        stopping=False):
    train_pool, divisor = train_rows.pool(target_mode)
    validation_pool, _ = validation_rows.pool(target_mode, divisor)
    model = CatBoostRegressor(
        iterations=iterations, depth=depth, l2_leaf_reg=l2, learning_rate=config["learning_rate"],
        loss_function="MAE", random_seed=config["random_seed"], thread_count=config["thread_count"],
        verbose=False, allow_writing_files=False,
    )
    kwargs = {"early_stopping_rounds": config["early_stopping_rounds"]} if stopping else {}
    model.fit(train_pool, eval_set=validation_pool, use_best_model=stopping, **kwargs)
    return model, train_pool, validation_pool


def metrics_at(model, pools, rows, iterations, mode):
    losses = model.get_evals_result()
    predictions = [model.predict(pool, ntree_end=iterations, thread_count=2) for pool in pools]
    return {
        "train_loss": losses["learn"]["MAE"][iterations - 1],
        "validation_loss": losses["validation"]["MAE"][iterations - 1],
        "train_usd": rows[0].score(predictions[0], mode),
        "validation_usd": rows[1].score(predictions[1], mode),
    }, predictions[1]


def scope_data(panel, scope, year):
    origin = f"{year}-01"
    months = pd.period_range(f"{year - 5}-01", periods=72, freq="M").astype(str).tolist()
    history, target_months = months[:60], months[60:]
    past = panel[panel.month.lt(origin)]
    targets = panel[panel.month.isin(target_months)]
    nominal = matrix(past, scope, "cents", history) / 100
    cohort = nominal.columns if scope == "company" else nominal.columns[(nominal.tail(12) > 0).sum() >= 6]
    sales = nominal.reindex(columns=cohort).to_numpy()
    qty = matrix(past, scope, "quantity", history).reindex(columns=cohort, fill_value=0).to_numpy()
    actual = (matrix(targets, scope, "cents", target_months)
              .reindex(columns=cohort, fill_value=0).to_numpy() / 100)
    assert sales.shape[0] == 60 and actual.shape == (12, len(cohort))
    assert len(cohort) > 0 and np.isfinite(actual).all()
    return months, cohort, sales, qty, actual, ordering_days(months, origin)


def product_metrics(actual, prediction, past_sales, ids):
    top_count = math.ceil(len(ids) / 10)
    revenue = past_sales[-12:].sum(axis=0)
    ranking = np.lexsort((ids.to_numpy(dtype=str), -revenue))
    top, rest = ranking[:top_count], ranking[top_count:]
    return {
        "top10pct": usd_metrics(actual[:, top], prediction[:, top]),
        "others": usd_metrics(actual[:, rest], prediction[:, rest]),
        "top_count": top_count,
        "series_count": len(ids),
        "top_actual_share_percent": 100 * float(actual[:, top].sum() / actual.sum()),
    }


def catboost_origin(panel, scope, year, config, modes, early_count, can_select, verify_reference):
    _, ids, sales, qty, actual, days = scope_data(panel, scope, year)
    calendar = config["use_calendar"][scope]
    blocks = [Rows.window(sales, qty, days, end, sales[end:end + 12], calendar)
              for end in (12, 24, 36, 48)]
    validation = Rows.window(sales, qty, days, 60, actual, calendar)
    assert validation.actual.size == actual.size
    train_rows = {width: Rows.concatenate(blocks[-(width // 12 - 1):])
                  for width in config["history_curve"]}
    design = config["reference"]
    ref_depth, ref_l2 = design["depth"], design["l2_leaf_reg"]
    reference_steps = design["iterations"]
    maximum = max(config["iteration_curve"])
    rows = train_rows[design["history"]], validation
    model, *pools = fit(*rows, ref_depth, ref_l2, maximum, config)
    assert model.get_all_params()["l2_leaf_reg"] == ref_l2
    reference, predict_reference = metrics_at(model, pools, rows, reference_steps, "normalized")
    reference_error = None
    if verify_reference:
        expected = pooled_boost(sales, qty, days, calendar)
        actual_prediction = predict_reference.clip(min=0).reshape(actual.shape) * sales[-12:].mean(axis=0)
        np.testing.assert_allclose(expected, actual_prediction, atol=1e-6, rtol=1e-10)
        reference_error = float(np.max(np.abs(expected - actual_prediction)))
    curves = {"depth": {}, "l2": {}, "history": {}, "iteration": {}}
    for label, values, default in (
        ("depth", config["depth_curve"], ref_depth),
        ("l2", config["l2_curve"], ref_l2),
        ("history", config["history_curve"], design["history"]),
    ):
        for value in values:
            key = str(value)
            if value == default:
                curves[label][key] = reference
                continue
            width = value if label == "history" else design["history"]
            data = train_rows[width], validation
            other, *other_pools = fit(
                *data, value if label == "depth" else ref_depth,
                value if label == "l2" else ref_l2, reference_steps, config
            )
            curves[label][key], _ = metrics_at(other, other_pools, data, reference_steps, "normalized")
    for step in config["iteration_curve"]:
        curves["iteration"][str(step)], _ = metrics_at(model, pools, rows, step, "normalized")
    early = None
    if can_select:
        stopped, *_ = fit(*rows, ref_depth, ref_l2, maximum, config, stopping=True)
        losses = stopped.get_evals_result()["validation"]["MAE"]
        n = stopped.tree_count_
        assert n == stopped.get_best_iteration() + 1
        np.testing.assert_allclose(
            stopped.predict(pools[1], thread_count=2),
            model.predict(pools[1], ntree_end=n, thread_count=2),
            rtol=1e-10, atol=1e-8,
        )
        early = {"best_tree_count": n, "evaluated_tree_count": len(losses),
                 "inner_validation_loss": losses[n - 1]}
    nested_early = None
    if early_count is not None:
        nested_early, _ = metrics_at(model, pools, rows, early_count, "normalized")
        nested_early["selected_tree_count"] = early_count
    product = {}
    if scope == "product":
        for mode in modes:
            if mode == "normalized":
                metrics, pred = reference, predict_reference * validation.scale
            else:
                variant, *variant_pools = fit(*rows, ref_depth, ref_l2, reference_steps, config, mode)
                metrics, pred = metrics_at(variant, variant_pools, rows, reference_steps, mode)
            product[mode] = {
                "metrics": metrics,
                "groups": product_metrics(actual, pred.clip(min=0).reshape(actual.shape), sales, ids),
            }
    clipping = np.count_nonzero(validation.actual > 20 * validation.scale)
    return {
        "series": len(ids),
        "reference": reference,
        "reference_max_abs_difference_usd": reference_error,
        "seasonal_naive": usd_metrics(actual, sales[-12:]),
        "curves": curves,
        "tree_logs": model.get_evals_result(),
        "inner_early_stopping": early,
        "outer_early_stopping": nested_early,
        "product_target": product,
        "validation_rows_clipped_in_loss": int(clipping),
    }


def company_origin(panel, year, config):
    months, _, sales, _, actual, days = scope_data(panel, "company", year)
    cpi, receipt = vintage(PHASE, f"{year}-01", "CPIAUCNS")
    prices = inflation_path(months, cpi)
    design = config["reference"]

    def estimates(width, damping):
        train, exposure, price = sales[-width:], days[-width - 12:], prices[-width - 12:]
        adjusted = train[:, 0] / price[:-12]
        rates = (adjusted / exposure[:-12]).reshape(-1, 12)
        fitted_share = mean_season((rates / rates.sum(axis=1, keepdims=True)).reshape(-1, 1))[:, 0]
        annual = adjusted.reshape(-1, 12).sum(axis=1)
        slope = np.clip(
            np.median(np.log(annual[1:] / annual[:-1])),
            -config["annual_log_slope_clip"], config["annual_log_slope_clip"],
        )
        shape = fitted_share * exposure.reshape(-1, 12)
        shape /= shape.sum(axis=1, keepdims=True)
        levels = annual[-1] * np.exp(damping * slope * np.arange(1 - len(annual), 2))
        fitted_and_forward = (shape * levels[:, None]).ravel()[:, None] * price[:, None]
        if width == design["history"] and damping == design["damping"]:
            np.testing.assert_allclose(fitted_and_forward[-12:], level_forecast(train, exposure, price, trend=True),
                                       rtol=1e-12, atol=1e-6)
        return {
            "train_usd": usd_metrics(train, fitted_and_forward[:-12]),
            "validation_usd": usd_metrics(actual, fitted_and_forward[-12:]),
            "clipped_real_annual_log_slope": float(slope),
        }

    return {
        "curves": {
            "damping": {str(value): estimates(design["history"], value) for value in config["damping_curve"]},
            "history": {str(value): estimates(value, design["damping"]) for value in config["history_curve"]},
        },
        "reference": estimates(design["history"], design["damping"]),
        "seasonal_naive": usd_metrics(actual, sales[-12:]),
        "cpi": {"as_of": receipt["vintage_as_of"], "last_observation": receipt["last_observation"]},
    }


def nested_pick(inner, outer):
    comparisons = [("reference", "reference", "", inner["reference"])]
    for parameter, values in inner["curves"].items():
        if parameter != "iteration":
            comparisons.extend((f"{parameter}={key}", parameter, key, result)
                               for key, result in values.items())
    name, parameter, key, inner_result = min(
        comparisons, key=lambda row: (row[3]["validation_usd"]["mae_usd"], row[0] != "reference", row[0])
    )
    outer_result = outer["reference"] if parameter == "reference" else outer["curves"][parameter][key]
    return {"choice": name, "inner_validation": inner_result["validation_usd"],
            "outer_validation": outer_result["validation_usd"]}


def main():
    result_path = OUT / "results.json"
    if result_path.exists():
        raise FileExistsError("Replay the audit in a new directory to preserve previous evidence")
    start = perf_counter()
    spec = load(OUT / "protocol.json")
    years = spec["origins"]
    if years != [2020, 2021, 2022, 2023] or spec["outer_origins"] != years[1:]:
        raise ValueError("Keep evaluation target years inside the registered development split")
    data, hashes, method = source_data(years)
    deadline = max(years)
    reports = {"company": {}, **{scope: {} for scope in SCOPES}}
    nested = {scope: {} for scope in reports}
    for year in years:
        reports["company"][year] = company_origin(data, year, spec["company"])
        for scope in SCOPES:
            previous = reports[scope].get(year - 1)
            count = previous["inner_early_stopping"]["best_tree_count"] if previous else None
            reports[scope][year] = catboost_origin(
                data, scope, year, spec["catboost"], spec["product_target"]["modes"],
                count, year < deadline, year == years[0]
            )
            print(f"{year} {scope} complete, {perf_counter() - start:.1f} seconds", flush=True)
        if year in spec["outer_origins"]:
            for scope in reports:
                nested[scope][year] = nested_pick(reports[scope][year - 1], reports[scope][year])
    if any(digest(ROOT / path) != sha for path, sha in hashes.items()):
        raise ValueError("Original input changed during the study")
    result = {
        "runtime": {"python": platform.python_version(), "pandas": pd.__version__,
                    "numpy": np.__version__, "catboost": catboost.__version__,
                    "seconds": round(perf_counter() - start, 2)},
        "input_sha256_before_after": hashes,
        "phase_five_selected": method,
        "reports": reports,
        "nested_fixed_choice": nested,
    }
    with result_path.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
