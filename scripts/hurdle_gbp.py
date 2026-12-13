"""Offline, fixed-origin revenue experiment. Run from root with PYTHONPATH=backend."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from app.baselines import future_months
from app.model_series import load_snapshot
from app.pooled_features import prepare_pooled_features
from forward_gbp import forecast

ROOT = Path("data/raw/dominicks")
OUTPUT = Path("artifacts/evaluations/hurdle-gbp")
HASHES = {
    "wtbr.csv": "b4c5420a1653a3ba632063b96c6646e2a70cb30f980ffa686296b7f34421c7cf",
    "wbat-csv.zip": "ec4b8e296b950b48fa658f2aa9ff11b539667061c2774ae176d2236b6e49af0a",
}


def blocks(frame, start, periods):
    # Require four valid weeks per store and UPC, never fill unknown sales with zero.
    stop = start + 4 * periods
    data = frame.loc[frame.WEEK.between(start, stop - 1) & frame.OK.eq(1)].copy()
    if data.duplicated(["STORE", "UPC", "WEEK"]).any():
        raise ValueError("Duplicate weekly observation")
    data["block"] = (data.WEEK - start) // 4
    data["value"] = data.PRICE * data.MOVE / data.QTY.where(data.QTY > 0)
    if not np.isfinite(data.value).all() or data.value.lt(0).any():
        raise ValueError("Invalid movement")
    grouped = data.groupby(["STORE", "UPC", "block"]).value.sum(min_count=4)
    return grouped.unstack().reindex(columns=range(periods)).to_numpy()


def external(name):
    path = ROOT / name
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != HASHES[name]:
            raise ValueError("Unexpected source checksum")
    return pd.read_csv(
        path, usecols=["STORE", "UPC", "WEEK", "OK", "PRICE", "MOVE", "QTY"]
    )


def features(history, lead):
    tail = history[:, -6:]
    if tail.shape[1] != 6 or not np.isfinite(tail).all() or (tail < 0).any():
        raise ValueError("Expected six complete periods")
    active = tail > 0
    count = active.sum(1)
    scale = tail.sum(1) / np.maximum(count, 1)
    ratio = tail / np.where(scale > 0, scale, 1)[:, None]
    gap = np.where(count, active[:, ::-1].argmax(1), 6)
    return np.column_stack(
        [
            ratio,
            count,
            gap,
            ratio.max(1),
            ratio[:, -3:].sum(1),
            active[:, -3:].sum(1),
            np.full(len(tail), lead),
        ]
    ), scale


def train(panel, prior=None, rounds=60):
    if (
        panel.size == 0
        or panel.shape[1] < 7
        or not np.isfinite(panel).all()
        or (panel < 0).any()
    ):
        raise ValueError(
            "Training requires finite nonnegative sales and at least seven periods"
        )
    samples, labels = [], []
    for end in range(6, panel.shape[1]):
        history = panel[:, :end]
        for lead in range(1, min(12, panel.shape[1] - end) + 1):
            x, scale = features(history, lead)
            keep = scale > 0
            samples.append(x[keep])
            labels.append(panel[keep, end + lead - 1] / scale[keep])
    x, y = np.vstack(samples), np.concatenate(labels)
    positive = y > 0
    if not positive.any():
        raise ValueError("No positive training outcomes")
    params = {
        "seed": 42,
        "nthread": 3,
        "max_depth": 3,
        "eta": 0.06,
        "min_child_weight": 12,
        "reg_lambda": 5,
        "subsample": 0.9,
    }
    models = []
    for i, (objective, rows, label) in enumerate(
        [
            ("binary:logistic", x, positive.astype(float)),
            ("reg:squarederror", x[positive], np.log1p(y[positive])),
        ]
    ):
        dm = xgb.DMatrix(rows, label=label, nthread=3)
        models.append(
            xgb.train(
                dict(params, objective=objective),
                dm,
                rounds,
                xgb_model=prior[i] if prior else None,
            )
        )
    return models


def predict(models, history, horizon):
    probability, amount = models
    result = []
    for lead in range(1, horizon + 1):
        x, scale = features(history, lead)
        # A small historical fallback lets long-dormant items reactivate.
        expected = probability.inplace_predict(x) * np.maximum(
            0, np.expm1(amount.inplace_predict(x))
        )
        result.append(np.where(scale > 0, scale * expected, history.mean(1) * 0.1))
    return np.column_stack(result)


def measure(actual, pred):
    if actual.shape != pred.shape or not np.isfinite(pred).all() or (pred < 0).any():
        raise ValueError("Invalid prediction")
    err = pred - actual
    total = actual.sum()
    return {
        "n": actual.size,
        "wape": 100 * abs(err).sum() / total if total else None,
        "bias": 100 * err.sum() / total if total else None,
        "mae": abs(err).mean(),
        "rmse": np.sqrt((err**2).mean()),
    }


def allocate(values, budget_reference):
    totals = values.sum(axis=0)
    factors = np.divide(
        budget_reference.sum(axis=0),
        totals,
        out=np.zeros_like(totals, dtype=float),
        where=totals > 0,
    )
    return np.where(totals > 0, values * factors, budget_reference)


def fit_window(matrix, company, end, h, prior=None, scope="product"):
    # Neither the fitting functions nor the allocation step receive future rows.
    hist = matrix[:, :end].copy()
    reference = forecast(hist, h, scope, company[:end])
    candidates = {"seasonal": hist[:, -12:][:, :h], "xgb": reference}
    for name, start in [("hurdle", None), ("transfer", prior)]:
        if name == "transfer" and start is None:
            continue
        raw = predict(train(hist, start), hist, h)
        candidates[name] = raw
        candidates[name + "_allocated"] = allocate(raw, reference)
    if prior is not None:
        # Same tree count as the warm start, trained solely on local observations.
        local = predict(train(hist, rounds=85), hist, h)
        candidates["local85"] = local
        candidates["local85_allocated"] = allocate(local, reference)
    return candidates


def category_check(prior):
    # Fixed training eligibility before seeing the following twelve four-week blocks.
    source = external("wbat-csv.zip")
    development = blocks(source, 128, 21)
    development = development[
        np.isfinite(development).all(1) & (development.sum(1) > 0)
    ]
    models = {
        key: train(development, seed)
        for key, seed in (("local", None), ("transfer", prior))
    }
    models["local85"] = train(development, rounds=85)
    panel = blocks(source, 286, 26)
    history = panel[:, :14]
    keep = np.isfinite(history).all(1) & ((history > 0).sum(1) >= 6)
    actual = panel[keep, 14:]
    valid = np.isfinite(actual)
    if not valid.any():
        raise ValueError("No valid transfer targets")
    results = []
    predictions = {
        key: predict(model, history[keep], 12) for key, model in models.items()
    }
    predictions["seasonal_52_weeks"] = history[keep, 1:13]
    for key, pred in predictions.items():
        row = dict(
            model=key,
            training_series=len(development),
            eligible=int(keep.sum()),
            coverage=float(valid.mean()),
            **measure(actual[valid], pred[valid]),
        )
        print(row, flush=True)
        results.append(row)
    pd.DataFrame(results).to_csv(OUTPUT / "category.csv", index=False)


def evaluate():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    toothbrush = external("wtbr.csv")
    ext = np.vstack([blocks(toothbrush, start, 21) for start in (1, 85)])
    ext = ext[np.isfinite(ext).all(1) & (ext.sum(1) > 0)]
    print("Complete source series", len(ext), flush=True)
    prior = train(ext, rounds=25)
    path = Path("data/canonical")
    snap = load_snapshot(
        path / "online_retail_II.csv", path / "online_retail_II.profile.json"
    )
    config = json.loads(Path("docs/contracts/experiment-v1.json").read_text())
    months = sorted(snap.complete)
    if months != future_months("2009-11", 24):
        raise ValueError("Unexpected months")
    company = np.array([snap.series["company"]["company"][m] for m in months], float)
    scores = []
    coverage = []
    for scope in ("product", "customer"):
        keys = prepare_pooled_features(snap, config, scope).eligible_entities
        matrix = np.array(
            [[snap.series[scope][k].get(m, 0) for m in months] for k in keys], float
        )
        for end in (12, 18):
            h = 24 - end
            hist = matrix[:, :end]
            actual = matrix[:, end:]
            candidates = fit_window(
                matrix, company, end, h, prior if scope == "product" else None, scope
            )
            coverage.append(
                {
                    "scope": scope,
                    "origin": months[end - 1],
                    "series": len(keys),
                    "fraction_company_revenue": actual.sum() / company[end:].sum(),
                }
            )
            volume = hist.sum(1)
            segments = {
                "all": np.ones(len(keys), bool),
                "high": volume >= np.quantile(volume, 0.9),
                "sparse": (hist > 0).sum(1) <= 0.6 * end,
            }
            for name, raw in candidates.items():
                pred = np.rint(raw)
                for segment, mask in segments.items():
                    if not mask.any():
                        continue
                    for lead in range(h + 1):
                        sl = slice(lead - 1, lead) if lead else slice(None)
                        result = measure(
                            actual[mask, sl] / 10000, pred[mask, sl] / 10000
                        )
                        scores.append(
                            dict(
                                scope=scope,
                                origin=months[end - 1],
                                model=name,
                                segment=segment,
                                lead=lead,
                                **result,
                            )
                        )
                        if not lead and segment == "all":
                            print(
                                scope,
                                end,
                                name,
                                round(result["wape"], 3),
                                round(result["bias"], 3),
                                flush=True,
                            )
    pd.DataFrame(scores).to_csv(OUTPUT / "metrics.csv", index=False)
    pd.DataFrame(coverage).to_csv(OUTPUT / "coverage.csv", index=False)
    category_check(prior)


if __name__ == "__main__":
    evaluate()
