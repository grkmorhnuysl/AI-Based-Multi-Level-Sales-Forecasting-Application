"""Compare day-seven forecast families on matching rolling-origin revenue panels."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from day_seven_blend_frontier import fit as fit_historical_oracle
from day_seven_weekly_pool import features as weekly_features
from product_month_start_revenue import load_sales
from scipy.optimize import minimize
from verify_day_seven_target import KEYS, read_panel

GAINS = (0.25, 0.5, 0.75, 1.0)
QUANTILES = (0.25, 0.5, 0.75)


def features(sales, dates, cutoff, horizon):
    core, scale = weekly_features(sales, dates, cutoff, horizon)
    cash, units = sales["revenue"], sales["quantity"]
    extra = []
    for width in (7, 28, 84):
        period = slice(cutoff - width, cutoff)
        quantity = units[:, period].sum(axis=1)
        extra.append(np.log1p(cash[:, period].sum(axis=1) / np.maximum(1, quantity)))
        recent = cash[:, period]
        previous = cash[:, max(0, cutoff - 2 * width) : cutoff - width]
        extra.append((recent.sum(axis=1) - previous.sum(axis=1)) / scale)
        extra.append(np.minimum(30, (recent > 0).sum(axis=1)))
    day = dates[cutoff].day_of_year
    phase = 2 * np.pi * day / 365.25
    extra.extend((np.full(len(scale), np.sin(phase)), np.full(len(scale), np.cos(phase))))
    extra.append(np.full(len(scale), horizon))
    return np.column_stack((core, *extra)).astype(np.float32), scale


def anchored_distribution(quantiles, total):
    envelope = np.sort(np.maximum(0, quantiles), axis=0)
    sums = envelope.sum(axis=1)
    high = np.searchsorted(sums, total)
    if high == 0 or high == len(sums):
        return envelope[0 if high == 0 else -1]
    gain = (total - sums[high - 1]) / (sums[high] - sums[high - 1])
    return envelope[high - 1] * (1 - gain) + envelope[high] * gain


def boost_models(train_x, current, ratio, unit_ratio, weights, scale, price, total, device):
    train = xgb.QuantileDMatrix(train_x, max_bin=128, nthread=4)
    test = xgb.QuantileDMatrix(current, max_bin=128, ref=train, nthread=4)
    params = dict(
        tree_method="hist",
        device=device,
        max_bin=128,
        max_depth=4,
        eta=0.07,
        min_child_weight=16,
        reg_lambda=12,
        nthread=4,
        seed=42,
    )
    options = {
        "xgb_log": ("reg:squarederror", np.log1p(ratio), np.sqrt(weights), {}),
        "xgb_l1": ("reg:absoluteerror", ratio, weights, {}),
        "xgb_huber": ("reg:pseudohubererror", ratio, weights, {"huber_slope": 0.3}),
        "xgb_tweedie": ("reg:tweedie", ratio, np.sqrt(weights), {"tweedie_variance_power": 1.4}),
        "xgb_units_poisson": ("count:poisson", unit_ratio, np.sqrt(weights), {}),
        "xgb_quantiles": (
            "reg:quantileerror",
            ratio,
            weights,
            {"quantile_alpha": np.array(QUANTILES)},
        ),
    }
    predictions = {}
    for name, (objective, label, weight, overrides) in options.items():
        train.set_info(label=label, weight=weight)
        fit = xgb.train(params | {"objective": objective} | overrides, train, num_boost_round=115)
        if device == "cuda" and '"device":"cuda:' not in fit.save_config():
            raise RuntimeError("Expected CUDA training")
        value = fit.predict(test)
        if name == "xgb_quantiles":
            for quantile, estimate in zip(QUANTILES, value.T, strict=True):
                predictions[f"xgb_q{quantile:g}"] = estimate * scale
            predictions[name] = anchored_distribution(value.T * scale, total)
            continue
        if name == "xgb_log":
            value = np.expm1(value)
        predictions[name] = value * scale * (price if name == "xgb_units_poisson" else 1)
    return predictions


def additional_boosters(train_x, current, ratio, weights, scale):
    import lightgbm as lgb
    from catboost import CatBoostRegressor

    data = lgb.Dataset(train_x, label=ratio, weight=weights)
    lightgbm = lgb.train(
        dict(
            objective="regression_l1",
            num_leaves=31,
            learning_rate=0.07,
            min_data_in_leaf=100,
            num_threads=4,
            verbosity=-1,
            seed=42,
        ),
        data,
        num_boost_round=140,
    )
    catboost = CatBoostRegressor(
        loss_function="MAE",
        depth=5,
        iterations=140,
        learning_rate=0.07,
        l2_leaf_reg=15,
        verbose=False,
        thread_count=4,
        random_seed=42,
        allow_writing_files=False,
    )
    catboost.fit(train_x, ratio, sample_weight=weights)
    return {
        "lightgbm_l1": lightgbm.predict(current) * scale,
        "catboost_l1": catboost.predict(current) * scale,
    }


def rate_models(cash, cutoff, horizon):
    trailing = cash[:, cutoff - 168 : cutoff]
    positive = trailing > 0
    outputs = {}
    for half_life in (14, 42, 90):
        weight = np.exp2(-np.arange(167, -1, -1) / half_life)
        outputs[f"ewma_{half_life}"] = trailing @ weight * horizon / weight.sum()
    # Estimate purchase frequency and transaction-day size on distinct time scales.
    recent = positive[:, -56:]
    frequency = (recent.sum(axis=1) + 14 * positive.mean(axis=1)) / 70
    size = trailing.sum(axis=1) / np.maximum(1, positive.sum(axis=1))
    outputs["intermittent"] = frequency * size * horizon
    previous_year = cutoff - 364
    if previous_year < 56:
        outputs["seasonal_364"] = outputs["ewma_42"]
        return outputs
    last_year = cash[:, previous_year : previous_year + horizon].sum(axis=1)
    previous_rate = cash[:, previous_year - 56 : previous_year].sum(axis=1)
    now = trailing[:, -56:].sum(axis=1)
    growth = np.clip((now + 100) / (previous_rate + 100), 0.4, 2.5)
    reliability = previous_rate / (previous_rate + 100)
    outputs["seasonal_364"] = (
        reliability * last_year * growth + (1 - reliability) * outputs["ewma_42"]
    )
    return outputs


def analog_models(known, samples, scale):
    # Recent rate and active-day count over the same 7, 28, and 84-day windows.
    columns = [4, 5, 18, 19, 29, 30]
    current = np.log1p(known[:, columns])
    past = np.stack([np.log1p(sample[1][:, columns]) for sample in samples])
    y = np.stack([sample[2] for sample in samples])
    distance = np.abs(past - current).sum(axis=2)
    weights = np.exp(-distance)
    result = {"analog_mean": (y * weights).sum(axis=0) / weights.sum(axis=0) * scale}
    order = np.argsort(y, axis=0)
    sorted_y = np.take_along_axis(y, order, axis=0)
    mass = np.take_along_axis(weights, order, axis=0).cumsum(axis=0)
    high = (mass >= 0.5 * mass[-1]).argmax(axis=0)
    result["analog_median"] = sorted_y[high, np.arange(len(scale))] * scale
    return result


def allocate(values, anchor):
    values = np.maximum(0, values)
    mass = values.sum()
    if not np.isfinite(mass):
        raise ValueError("Expected finite forecasts")
    return values * (anchor.sum() / mass) if mass > 0 else anchor.copy()


def load_panel(archive, control_path):
    control = read_panel(control_path, "forecast").rename(columns={"forecast": "anchor"})
    selection = pd.read_csv(
        archive, dtype={"product": str}, usecols=[*KEYS, "observed", "actual", "d4_q0_alloc"]
    )
    selection = selection.loc[selection.month.between("2010-12", "2011-05")].rename(
        columns={"d4_q0_alloc": "anchor"}
    )
    panel = pd.concat([selection, control], ignore_index=True).sort_values(KEYS)
    return panel, control["product"].unique(), control.month.min()


def fit_ensemble(selection, columns, anchor_min):
    design = selection[columns].to_numpy()
    actual = selection.actual.to_numpy()

    # Smooth the absolute-error objective for a small constrained weight fit.
    def objective(weights):
        error = design @ weights - actual
        loss = np.hypot(error, 3)
        return loss.mean(), design.T @ (error / loss) / len(error)

    start = np.eye(1, design.shape[1]).ravel()
    result = minimize(
        objective,
        start,
        jac=True,
        method="SLSQP",
        bounds=[(anchor_min, 1), *[(0, 1)] * (len(columns) - 1)],
        constraints={"type": "eq", "fun": lambda w: w.sum() - 1, "jac": lambda w: np.ones_like(w)},
        options={"ftol": 1e-9, "maxiter": 150},
    )
    if not result.success:
        raise RuntimeError(result.message)
    return result.x


def forecast_candidates(sales_path, archive, control_path, output, device, extras):
    panel, products, first_control = load_panel(archive, control_path)
    dates = pd.date_range("2009-12-01", pd.Period(panel.month.max()).end_time.normalize())
    sales = load_sales(sales_path, products, dates)
    cash, units = sales["revenue"], sales["quantity"]
    samples = {horizon: [] for horizon in (21, 22, 23, 24)}
    for cutoff in range(168, len(dates) - 24, 5):
        for horizon in samples:
            matrix, scale = features(sales, dates, cutoff, horizon)
            end = cutoff + horizon
            samples[horizon].append(
                (
                    end,
                    matrix,
                    cash[:, cutoff:end].sum(axis=1) / scale,
                    units[:, cutoff:end].sum(axis=1) / scale,
                    scale,
                )
            )
    for month, rows in panel.groupby("month", sort=True):
        period = pd.Period(month)
        issue = dates.get_loc(period.start_time)
        cutoff, horizon = issue + 7, period.days_in_month - 7
        end = cutoff + horizon
        np.testing.assert_array_equal(rows["product"], products)
        observed = cash[:, issue:cutoff].sum(axis=1)
        np.testing.assert_allclose(observed, rows.observed, atol=1e-4)
        np.testing.assert_allclose(cash[:, issue:end].sum(axis=1), rows.actual, atol=1e-4)
        history = [sample for sample in samples[horizon] if sample[0] <= issue]
        train_x, target, unit_target, train_scale = (
            np.concatenate(values)
            for values in zip(*(sample[1:] for sample in history), strict=True)
        )
        x, scale = features(sales, dates, cutoff, horizon)
        weights = train_scale / np.median(train_scale)
        weights *= np.repeat(
            [np.exp2(-(issue - sample[0]) / 180) for sample in history], len(products)
        )
        price = cash[:, cutoff - 84 : cutoff].sum(axis=1) / np.maximum(
            1, units[:, cutoff - 84 : cutoff].sum(axis=1)
        )
        anchor = rows.anchor.to_numpy() - observed
        models = rate_models(cash, cutoff, horizon) | analog_models(x, history, scale)
        models |= boost_models(
            train_x, x, target, unit_target, weights, scale, price, anchor.sum(), device
        )
        if extras:
            models |= additional_boosters(train_x, x, target, weights, scale)
        forecasts = {name: observed + allocate(raw, anchor) for name, raw in models.items()}
        result = pd.concat([rows, pd.DataFrame(forecasts, index=rows.index)], axis=1)
        result.to_csv(
            output,
            index=False,
            mode="x" if month == panel.month.min() else "a",
            header=month == panel.month.min(),
        )
        print(
            month,
            len(models),
            "models",
            "selection" if month < first_control else "historical",
            flush=True,
        )


def evaluate(path, output, diagnose=False):
    rows = pd.read_csv(path, dtype={"product": str})
    model_columns = rows.columns.difference(
        [*KEYS, "observed", "actual", "anchor"], sort=False
    ).tolist()
    earlier = rows.month.lt("2011-06")
    later = ~earlier
    if rows.loc[earlier, "month"].nunique() != 6 or rows.loc[later, "month"].nunique() != 6:
        raise ValueError("Expected six selection months and six historical comparison months")
    columns = ["anchor", *model_columns]
    candidates = {("anchor", 0): rows.anchor.to_numpy()}
    for name in model_columns:
        for gain in GAINS:
            candidates[name, gain] = ((1 - gain) * rows.anchor + gain * rows[name]).to_numpy()
    for limit in (0, 0.5, 0.75):
        weights = fit_ensemble(rows.loc[earlier], columns, limit)
        print(
            "Ensemble anchor floor",
            limit,
            dict(zip(columns, weights.round(6), strict=True)),
            flush=True,
        )
        prediction = rows.anchor.to_numpy(copy=True)
        prediction[later] = rows.loc[later, columns].to_numpy() @ weights
        for month in sorted(rows.loc[earlier, "month"].unique())[2:]:
            previous_weights = fit_ensemble(rows.loc[rows.month.lt(month)], columns, limit)
            current = rows.month.eq(month)
            prediction[current] = rows.loc[current, columns].to_numpy() @ previous_weights
        candidates["ensemble", limit] = prediction
    report = []
    for (name, variant), prediction in candidates.items():
        error = prediction - rows.actual
        record = {"model": name, "variant": variant}
        for label, mask in (("selection", earlier), ("historical", later)):
            denominator = rows.loc[mask, "actual"].sum()
            record[f"{label}_wape"] = 100 * error[mask].abs().sum() / denominator
            record[f"{label}_bias"] = 100 * error[mask].sum() / denominator
        report.append(record)
    scores = pd.DataFrame(report).sort_values("selection_wape", kind="stable")
    scores.to_csv(output, mode="x", index=False)
    print(scores.head(12).to_string(index=False))
    if diagnose:
        control = rows.loc[later]
        remaining = control.anchor - control.observed
        rank = remaining.groupby(control.month).rank(method="first", ascending=False)
        groups = np.select([control.observed.eq(0), rank.le(481)], [0, 1], default=2)
        predictions = control[columns].to_numpy()
        actual = control.actual.to_numpy()
        weights = fit_historical_oracle(predictions, actual, groups, 0, 0.05)
        error = (predictions * weights[groups]).sum(axis=1) - actual
        print(
            "Historical diagnostic using actuals to fit weights",
            {
                "wape": 100 * np.abs(error).sum() / actual.sum(),
                "bias": 100 * error.sum() / actual.sum(),
            },
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    forecast_parser = commands.add_parser("forecast")
    for field in ("sales_path", "archive", "control_path", "output"):
        forecast_parser.add_argument(field, type=Path)
    forecast_parser.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    forecast_parser.add_argument("--extras", action="store_true")
    evaluate_parser = commands.add_parser("score")
    for field in ("path", "output"):
        evaluate_parser.add_argument(field, type=Path)
    evaluate_parser.add_argument("--diagnose", action="store_true")
    args = vars(parser.parse_args())
    command = args.pop("command")
    (forecast_candidates if command == "forecast" else evaluate)(**args)
