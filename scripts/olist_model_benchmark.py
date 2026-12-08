"""Compare day-seven Olist product-revenue models with chronological model selection."""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from olist_delivery_revenue import (
    DELIVERED,
    EXPECTED,
    PURCHASE,
    aggregate,
    build_example,
    load,
)
from scipy.optimize import nnls
from segment_forecast import fit, issue, scores

VALIDATION_START = "2017-10"
VALIDATION_END = "2018-03"
CONTROL_END = "2018-08"
REFERENCE = "reference"


def features(rows, products, month):
    start = month.start_time
    cutoff = start + pd.Timedelta(days=7)
    end = (month + 1).start_time
    asof = rows.loc[rows[PURCHASE] < cutoff].copy()
    asof.loc[asof[DELIVERED] >= cutoff, DELIVERED] = pd.NaT
    _, basic, scale, observed, _, due = build_example(asof, products, month)
    pending = asof.loc[asof[DELIVERED].isna()]
    recent_purchase = asof[PURCHASE].ge(cutoff - pd.Timedelta(days=7))
    last_month = asof[DELIVERED].ge((month - 1).start_time) & asof[DELIVERED].lt(start)
    extended = np.column_stack(
        [
            basic,
            aggregate(asof.loc[recent_purchase], products) / scale,
            aggregate(asof.loc[last_month], products) / scale,
            aggregate(
                pending.loc[
                    pending[EXPECTED].between(
                        cutoff, cutoff + pd.Timedelta(days=7), inclusive="left"
                    )
                ],
                products,
            )
            / scale,
            aggregate(
                pending.loc[
                    pending[EXPECTED].between(
                        cutoff + pd.Timedelta(days=7), end, inclusive="left"
                    )
                ],
                products,
            )
            / scale,
            aggregate(
                pending.loc[pending[PURCHASE].ge(cutoff - pd.Timedelta(days=7))],
                products,
            )
            / scale,
        ]
    )
    realized = aggregate(
        rows.loc[rows[DELIVERED].between(start, end, inclusive="left")], products
    )
    if (realized + 1e-6 < observed).any():
        raise ValueError(
            "Closed-month revenue is below realized revenue at the forecast cutoff"
        )
    return basic, extended, scale, observed, due, np.maximum(observed, realized)


def train_month(history, current, device, save_to=None):
    basic, extended, scale, observed, due, _ = current
    n = len(history[0][2])
    past_basic = np.concatenate([row[0] for row in history])
    past_extended = np.concatenate([row[1] for row in history])
    weights = np.concatenate([row[2] for row in history])
    target = np.concatenate([(row[5] - row[3]) / row[2] for row in history])
    if n != len(scale):
        raise ValueError(
            "Training and forecast product panels must use the same feature shape"
        )
    predictions = {}
    params = {
        "device": device,
        "tree_method": "hist",
        "eta": 0.05,
        "max_depth": 3,
        "nthread": 2,
        "seed": 42,
    }

    def boost(name, train_x, future_x, labels, loss, weight, mask=None, **settings):
        if mask is None:
            mask = slice(None)
        model = xgb.train(
            {**params, "objective": loss, **settings},
            xgb.DMatrix(
                train_x[mask], label=labels[mask], weight=weight[mask], nthread=2
            ),
            100,
        )
        if device == "cuda" and not json.loads(model.save_config())["learner"][
            "generic_param"
        ]["device"].startswith("cuda"):
            raise RuntimeError("CUDA training requested but XGBoost selected CPU")
        if save_to is not None:
            model.save_model(save_to / f"{name}.ubj")
        return model.predict(xgb.DMatrix(future_x, nthread=2))

    log = boost(
        "reference-log",
        past_basic,
        basic,
        np.log1p(target),
        "reg:squarederror",
        weights,
    )
    median = boost(
        "reference-median",
        past_basic,
        basic,
        target,
        "reg:quantileerror",
        weights,
        quantile_alpha=0.5,
    )
    predictions[REFERENCE] = (np.maximum(0, np.expm1(log)) + np.maximum(0, median)) / 2
    predictions["quantile65"] = boost(
        "quantile65",
        past_extended,
        extended,
        target,
        "reg:quantileerror",
        weights,
        quantile_alpha=0.65,
    )
    predictions["tweedie"] = boost(
        "tweedie",
        past_extended,
        extended,
        target,
        "reg:tweedie",
        weights,
        tweedie_variance_power=1.4,
    )
    predictions["poisson"] = boost(
        "poisson", past_extended, extended, target, "count:poisson", weights
    )
    positive = target > 0
    occurrence = boost(
        "hurdle-occurrence",
        past_extended,
        extended,
        positive.astype(float),
        "binary:logistic",
        np.sqrt(weights),
    )
    size = boost(
        "hurdle-size",
        past_extended,
        extended,
        target,
        "reg:tweedie",
        weights,
        mask=positive,
        tweedie_variance_power=1.4,
    )
    predictions["hurdle"] = occurrence * size
    columns = [1, 2, 4, 5, 7, 9, 10, 11, 12, 13]
    x = np.column_stack([np.ones(len(target)), past_extended[:, columns]])
    matrix = np.column_stack([np.ones(len(scale)), extended[:, columns]])
    weight = np.sqrt(weights)
    # Penalize non-intercept coefficients, leaving the default product-level rate available.
    penalty = np.diag(np.r_[0.0, np.full(len(columns), 25.0)])
    coefficients, _ = nnls(
        np.vstack([x * weight[:, None], penalty]),
        np.r_[target * weight, np.zeros(x.shape[1])],
    )
    predictions["nonnegative_ridge"] = matrix @ coefficients
    predictions["ensemble"] = np.mean(
        [predictions[name] for name in ("tweedie", "hurdle", "nonnegative_ridge")],
        axis=0,
    )
    predictions["pending_plus_pace"] = due * 0.5 / scale + 0.5 * basic[:, 2]
    if save_to is not None:
        write(
            save_to / "ridge.json",
            {"feature_columns": columns, "coefficients": coefficients.tolist()},
        )
    return {
        name: observed + scale * np.maximum(0, y) for name, y in predictions.items()
    }


def calibrate(frame, past, fields):
    if len(past) < 3:
        return
    recent = pd.concat(past[-3:], ignore_index=True)
    target = (recent.actual - recent.observed).sum()
    for name in fields:
        predicted = (recent[name] - recent.observed).sum()
        multiplier = np.clip(target / predicted, 0.5, 2.0) if predicted > 0 else 1.0
        frame[name + "_cal"] = frame.observed + multiplier * (
            frame[name] - frame.observed
        )


def full_metrics(frame, name):
    error, bias = scores(frame.actual, frame[name])
    return {
        "wape": error,
        "bias": bias,
        "mae": float((frame.actual - frame[name]).abs().mean()),
    }


def compare(frame, fields):
    return {name: full_metrics(frame, name) for name in fields}


def write(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, allow_nan=False)


def benchmark(source, output, device):
    output.mkdir(parents=True, exist_ok=False)
    models = output / "models"
    models.mkdir()
    start = time.perf_counter()
    data = load(source)
    products = (
        data.loc[
            data[DELIVERED].between(
                pd.Timestamp("2017-01-01"), pd.Timestamp("2017-07-01"), inclusive="left"
            )
        ]
        .groupby("product_id")
        .price.sum()
        .nlargest(1000)
        .index
    )
    if len(products) != 1000:
        raise ValueError(
            "Expected 1,000 products ranked by January–June 2017 delivered value"
        )
    first_mask = data.product_id.isin(products[:500])
    primary = data.loc[first_mask]
    secondary = data.loc[data.product_id.isin(products[500:])]
    history = []
    panel = []
    controls = []
    raw_fields = None
    selection = None
    transfer = None
    for month in pd.period_range("2017-02", CONTROL_END, freq="M"):
        label = str(month)
        current = features(primary, products[:500], month)
        if label >= "2017-07":
            final_month = label == CONTROL_END
            if final_month:
                held = features(secondary, products[500:], month)
                # Train only on the primary group and issue forecasts for each set separately.
                transfer_preds = train_month(history, held, device)
                transfer = pd.DataFrame(
                    {
                        "month": label,
                        "product": products[500:],
                        "observed": held[3],
                        "due": held[4],
                        "actual": held[5],
                        **transfer_preds,
                    }
                )
                calibrate(transfer, panel, list(transfer_preds))
                transfer["selected"] = transfer[selection["global"]]
                transfer["segment"] = issue(transfer, selection["segment"])
            preds = train_month(
                history, current, device, models if final_month else None
            )
            raw_fields = list(preds)
            row = pd.DataFrame(
                {
                    "month": label,
                    "product": products[:500],
                    "observed": current[3],
                    "due": current[4],
                    "actual": current[5],
                    **preds,
                }
            )
            calibrate(row, panel, raw_fields)
            if label > VALIDATION_END:
                row["selected"] = row[selection["global"]]
                row["segment"] = issue(row, selection["segment"])
                controls.append(row)
            panel.append(row)
            if label == VALIDATION_END:
                validation = pd.concat(panel, ignore_index=True).query(
                    "month >= @VALIDATION_START"
                )
                fields = raw_fields + [name + "_cal" for name in raw_fields]
                metrics = compare(validation, fields)
                selected = min(
                    fields,
                    key=lambda name: (
                        abs(metrics[name]["bias"]) > 5,
                        metrics[name]["wape"],
                        name,
                    ),
                )
                selection = {
                    "global": selected,
                    "segment": fit(validation, "due", fields, label),
                }
                write(
                    output / "frozen_selection.json",
                    {"chosen": selection, "metrics": metrics},
                )
                print("FROZEN", json.dumps(selection), flush=True)
            print("Finished", label, flush=True)
        history.append(current)

    fields = (
        raw_fields + [name + "_cal" for name in raw_fields] + ["selected", "segment"]
    )
    control = pd.concat(controls, ignore_index=True)
    assert not control.duplicated(["month", "product"]).any()
    all_rows = pd.concat(panel, ignore_index=True)
    all_rows.to_csv(output / "primary_predictions.csv", index=False, mode="x")
    transfer.to_csv(output / "held_product_predictions.csv", index=False, mode="x")
    results = {
        "device": device,
        "elapsed_seconds": time.perf_counter() - start,
        "selection_period": [VALIDATION_START, VALIDATION_END],
        "selection": selection,
        "historical_control": compare(control, fields),
        "historical_control_by_month": {
            label: compare(frame, [REFERENCE, "selected", "segment"])
            for label, frame in control.groupby("month", sort=True)
        },
        "august_held_products_501_to_1000": compare(transfer, fields),
    }
    write(output / "benchmark_results.json", results)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("data/raw/olist"))
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    benchmark(**vars(parser.parse_args()))
