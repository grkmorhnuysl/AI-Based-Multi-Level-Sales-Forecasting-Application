"""Forward test of day-7 open-order features using Olist's previously unscored August 2018."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from app.day21_revenue import predict
from olist_delivery_revenue import DELIVERED, PURCHASE, aggregate, build_example, load
from segment_forecast import fit, issue, scores

SOURCE = Path("data/raw/olist")
TARGET = pd.Period("2018-08")
VALIDATION = "2018-03"
OPTIONS = ("sales_history", "open_orders")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write(path, payload):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, allow_nan=False, indent=2)


def source_identity():
    return {
        path.name: digest(path)
        for path in [
            *sorted(SOURCE.glob("*.gz")),
            Path(__file__),
            Path("scripts/olist_delivery_revenue.py"),
            Path("scripts/segment_forecast.py"),
        ]
    }


def train_and_forecast(examples, feature_data, feature, observed, scale):
    x = np.concatenate([item[feature] for item in examples])
    y = np.concatenate([(item[4] - item[3]) / item[2] for item in examples])
    w = np.concatenate([item[2] for item in examples])
    output = []
    for quantile in (None, 0.5):
        params = {"eta": 0.05, "max_depth": 3, "nthread": 2, "seed": 42}
        if quantile is None:
            params["objective"] = "reg:squarederror"
        else:
            params.update(objective="reg:quantileerror", quantile_alpha=quantile)
        matrix = xgb.DMatrix(
            x, label=np.log1p(y) if quantile is None else y, weight=w, nthread=2
        )
        model = xgb.train(params, matrix, 100)
        prediction = model.predict(xgb.DMatrix(feature_data[feature], nthread=2))
        output.append(
            np.maximum(0, np.expm1(prediction) if quantile is None else prediction)
        )
    return observed + scale * np.mean(output, axis=0)


def predict_month(history, products, month):
    cutoff = month.start_time + pd.Timedelta(days=7)
    asof = history.loc[history[PURCHASE] < cutoff].copy()
    asof.loc[asof[DELIVERED] >= cutoff, DELIVERED] = pd.NaT
    examples = [
        build_example(asof, products, past)
        for past in pd.period_range("2017-02", month - 1, freq="M")
    ]
    feature_data = build_example(asof, products, month)
    observed, scale, due = feature_data[3], feature_data[2], feature_data[5]
    frame = pd.DataFrame(
        {
            "month": str(month),
            "product": products,
            "observed": observed,
            "due_open_brl": due,
        }
    )
    for i, method in enumerate(OPTIONS):
        frame[method] = train_and_forecast(examples, feature_data, i, observed, scale)
    return frame


def totals(frame):
    out = {}
    for name in (*OPTIONS, "selected"):
        wape, bias = scores(frame.actual, frame[name])
        error = frame[name] - frame.actual
        out[name] = {
            "wape": wape,
            "bias": bias,
            "mae": float(error.abs().mean()),
            "rmse": float((error.pow(2).mean()) ** 0.5),
        }
    return out


def score_day21(folder):
    plan = json.loads((folder / "olist_forward_plan.json").read_bytes())
    products = plan["products"]
    month = pd.Period(plan["target"])
    begin = month.start_time
    prior = (month - 1).start_time
    end = (month + 1).start_time
    cutoff = begin + pd.Timedelta(days=21)
    rows = load(SOURCE)
    rows = rows.loc[rows.product_id.isin(products)].copy()
    last = rows.loc[rows[DELIVERED].ge(prior) & rows[DELIVERED].lt(begin)]
    baseline = {
        product: round(value * 10000)
        for product, value in zip(
            products, aggregate(last, pd.Index(products)), strict=True
        )
    }
    known = rows.loc[
        rows[DELIVERED].ge(begin - pd.DateOffset(years=1)) & rows[DELIVERED].lt(cutoff)
    ].copy()
    known["day"] = known[DELIVERED].dt.date
    daily = [
        (day, prod, round(value * 10000))
        for (day, prod), value in known.groupby(["day", "product_id"])
        .price.sum()
        .items()
    ]
    pred = pd.DataFrame(predict(begin.date(), baseline, daily)).set_index("product")
    pred["last_month"] = pd.Series(baseline)
    pred["observed_run_rate"] = (pred.observed_units * month.days_in_month / 21).round()
    pred["actual"] = [
        round(v * 10000)
        for v in aggregate(
            rows.loc[rows[DELIVERED].ge(begin) & rows[DELIVERED].lt(end)], pred.index
        )
    ]
    results = {}
    for k in ("last_month", "observed_run_rate", "forecast_units"):
        error = (pred[k] - pred.actual) / 10000
        wape, bias = scores(pred.actual, pred[k])
        results[k] = {
            "wape": wape,
            "bias": bias,
            "mae": float(error.abs().mean()),
            "rmse": float((error.pow(2).mean()) ** 0.5),
        }
    with (folder / "olist_21day_result.json").open("x", encoding="utf8") as stream:
        json.dump(results, stream, indent=2)
    print(json.dumps(results, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["select", "test", "day21"])
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    output = args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    plan_path = output / "olist_forward_plan.json"
    predictions_path = output / "olist_forward_predictions.csv"
    if args.mode == "day21":
        score_day21(output)
        return
    rows = load(SOURCE)
    identity = source_identity()
    if args.mode == "select":
        earlier = rows.loc[
            rows[DELIVERED].ge("2017-01-01") & rows[DELIVERED].lt("2017-07-01")
        ]
        products = earlier.groupby("product_id").price.sum().nlargest(500).index
        panel = []
        for month in pd.period_range("2017-07", VALIDATION, freq="M"):
            forecasts = predict_month(rows, products, month)
            forecasts["actual"] = build_example(rows, products, month)[4]
            panel.append(forecasts)
        validation = pd.concat(panel, ignore_index=True)
        policy = fit(validation, "due_open_brl", list(OPTIONS), VALIDATION)
        future = predict_month(rows, products, TARGET)
        future["selected"] = issue(future, policy)
        future.to_csv(predictions_path, index=False, mode="x")
        write(
            plan_path,
            {
                "source": identity,
                "target": str(TARGET),
                "products": list(products),
                "policy": policy,
                "validation_period": ["2017-07", VALIDATION],
                "predictions_sha256": digest(predictions_path),
            },
        )
        print("Selection locked", policy)
    else:
        plan = json.loads(plan_path.read_bytes())
        assert (plan["source"], plan["target"], plan["predictions_sha256"]) == (
            identity,
            str(TARGET),
            digest(predictions_path),
        )
        write(output / "olist_forward_receipt.json", {"plan_sha256": digest(plan_path)})
        end = (TARGET + 1).start_time
        delivered = rows.loc[
            rows[DELIVERED].ge(TARGET.start_time) & rows[DELIVERED].lt(end)
        ]
        days = delivered[DELIVERED].dt.normalize().nunique()
        assert days == TARGET.days_in_month, (
            "Target lacks delivery records on some days"
        )
        frame = pd.read_csv(predictions_path, dtype={"product": str})
        assert list(frame["product"]) == plan["products"]
        frame["actual"] = aggregate(delivered, pd.Index(frame["product"]))
        frame.to_csv(output / "olist_forward_scored.csv", index=False, mode="x")
        due = frame.due_open_brl > 0
        result = {
            "target": str(TARGET),
            "receipt": digest(plan_path),
            "target_days_with_deliveries": days,
            "max_delivery": rows[DELIVERED].max().isoformat(),
            "products": len(frame),
            "total": float(frame.actual.sum()),
            "products_with_due_orders": int(due.sum()),
            "due_total": float(frame.due_open_brl.sum()),
            "scores": totals(frame),
            "scores_due": totals(frame[due]),
            "scores_without_due": totals(frame[~due]),
        }
        write(output / "olist_forward_result.json", result)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
