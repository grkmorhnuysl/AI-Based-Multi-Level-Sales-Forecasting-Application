"""Two separate fixed-origin development studies. Run from repository root."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_gbp import PARAM, predict
from astra_iowa_data import digest
from hurdle_gbp import allocate
from repeat_gbp import read_sales, state

DC = Path("data/raw/dataco/order-lines.csv.gz")
PARAMS = dict(PARAM, objective="reg:tweedie", tweedie_variance_power=1.5)


def matrix(events, keys):
    return (
        events.groupby(["id", "month"])
        .units.sum()
        .unstack(fill_value=0)
        .reindex(index=keys, columns=range(12), fill_value=0)
        .to_numpy(float)
    )


def invoice_data(data, scope):
    partner = "customer" if scope == "product" else "product"
    frame = data.rename(
        columns={scope + "_id": "id", partner + "_id": "partner"}
    ).copy()
    frame["bill"] = frame.groupby(["month", "invoice_no"]).units.transform("sum")
    return frame


def design_at(frame, values, end):
    prior = frame.loc[frame.month < end]
    threshold = prior.drop_duplicates(["month", "invoice_no"]).bill.quantile(0.9)
    recent = prior.loc[prior.month.ge(end - 4) & prior.id.notna()]
    features, scale = state(recent, values.iloc[:, :end], end)
    big = recent[recent.bill >= threshold]
    partners = big.groupby(["id", "partner"]).agg(
        n=("invoice_no", "nunique"), cash=("units", "sum")
    )
    info = pd.DataFrame(index=values.index)
    info["count"] = big.groupby("id").invoice_no.nunique()
    info["repeat"] = partners.cash.where(partners.n >= 2, 0).groupby(level=0).sum()
    info["largest"] = partners.cash.groupby(level=0).max()
    info[["repeat", "largest"]] = info[["repeat", "largest"]].div(
        np.maximum(1, 4 * scale), axis=0
    )
    share = matrix(big, values.index)[:, end - 4 : end] / np.maximum(1, scale[:, None])
    return np.column_stack([features, share, info.fillna(0)]), scale, threshold


def forecast(data, scope):
    past = data[data.month.between(0, 11)]
    keys, prior, _ = predict(past, scope)
    frame = invoice_data(past, scope)
    company = past.groupby("month").units.sum().to_numpy(float)
    values = frame.groupby(["id", "month"]).units.sum().unstack(fill_value=0)
    samples = []
    for end in range(4, 12):
        features, scale, threshold = design_at(frame, values, end)
        valid = scale > 0
        bulk = matrix(frame[frame.bill >= threshold], values.index[valid])
        for target in range(end, 12):
            base = scale[valid] * company[target] / company[end - 4 : end].mean()
            x = np.column_stack([features[valid], np.full(len(base), target - end + 1)])
            samples.append(
                (
                    x,
                    values.iloc[valid, target].to_numpy() / base,
                    bulk[:, target] / base,
                    np.sqrt(base),
                )
            )
    x, total, big, w = [np.concatenate(a) for a in zip(*samples, strict=True)]
    features, scale, threshold = design_at(frame, values.loc[keys], 12)
    design = np.column_stack(
        [np.repeat(features, 12, axis=0), np.tile(np.arange(1, 13), len(keys))]
    )
    hist = values.loc[keys].to_numpy(float)
    correction = np.clip(
        0.8 + 0.2 * hist / np.maximum(1, hist.mean(1, keepdims=True)), 0.8, 1.5
    )
    levels = np.where(scale > 0, scale, 0.05 * hist.mean(1))

    def train(y):
        dm = xgb.DMatrix(x, label=y, weight=w / w.mean(), nthread=2)
        return (
            xgb.train(PARAMS, dm, 75).inplace_predict(design).reshape(len(keys), 12)
            * correction
            * levels[:, None]
        )

    normal, large = train(total - big), train(big)
    ref = prior["calendar"]
    split = allocate(normal + large, ref)
    pred = {
        "reference": prior["common"] if scope == "product" else ref,
        "single": allocate(train(total), ref),
        "split": split,
        "blend": (split + prior["common"]) / 2,
    }
    for p in pred.values():
        np.testing.assert_allclose(p.sum(0), ref.sum(0))
    return (
        np.asarray(keys, str),
        hist / 10000,
        threshold,
        pred,
        split * large / (large + normal),
    )


def evaluate_gbp(data, scope):
    keys, hist, threshold, pred, large = forecast(data, scope)
    test = invoice_data(data[data.month.between(12, 23)], scope)
    test["month"] -= 12
    y = matrix(test, keys) / 10000
    bulk = test[test.bill.ge(threshold) & test.id.isin(keys)]
    actual = matrix(bulk, keys) / 10000
    past = data[data.month < 12]
    pair = ["customer_id", "product_id"]
    linked = bulk.rename(
        columns={"id": scope + "_id", "partner": pair[int(scope == "customer")]}
    )
    known = pd.MultiIndex.from_frame(linked[pair]).isin(
        pd.MultiIndex.from_frame(past[pair].dropna())
    )
    buyer = linked.customer_id
    bucket = np.select(
        [buyer.isna(), known, buyer.isin(past.customer_id.dropna())],
        ["unknown", "repeat", "new_pair"],
        default="new_buyer",
    )
    shares = linked.groupby(bucket).units.sum() / linked.units.sum()
    normal = pred["split"] - large

    def profile(a):
        return a / np.maximum(a.sum(1, keepdims=True), 1e-15)

    pred["oracle_amount"] = normal + profile(large) * actual.sum(1, keepdims=True)
    pred["oracle_shape"] = normal + np.where(
        actual.sum(1, keepdims=True) > 0,
        profile(actual) * large.sum(1, keepdims=True),
        large,
    )
    pred["oracle_both"] = normal + actual
    return dict(
        keys=keys,
        hist=hist,
        y=y,
        large=large,
        actual_large=actual,
        threshold=threshold / 10000,
        shares=shares.reindex(
            ["unknown", "repeat", "new_pair", "new_buyer"], fill_value=0
        ).to_numpy(),
        **pred,
    )


def read_dc():
    if digest(DC) != "e704ab32b89b721f56f17cd344fc7042771108c4bfeab7417e9d7018464470da":
        raise ValueError("DataCo checksum mismatch")
    d = pd.read_csv(DC, dtype={"product_id": str})
    for k in ["order_at", "shipped_at"]:
        d[k] = pd.to_datetime(d[k], format="%m/%d/%Y %H:%M")
    if (
        d.isna().any().any()
        or (d.shipped_at < d.order_at).any()
        or (d.line_amount <= 0).any()
    ):
        raise ValueError("Check dates and amounts")
    return d


def shipment(d, month, keys):
    idx = month.between(0, 11)
    return (
        d.loc[idx]
        .groupby(["product_id", month[idx]])
        .line_amount.sum()
        .unstack(fill_value=0)
        .reindex(index=keys, columns=range(12), fill_value=0)
        .to_numpy(float)
    )


def open_orders(data, start):
    past = data.loc[data.order_at < start.start_time].copy()
    past["shipped_at"] = past.shipped_at.where(past.shipped_at < start.start_time)
    keys = np.unique(past.product_id.to_numpy(str))
    month = (
        past.shipped_at.dt.year * 12
        + past.shipped_at.dt.month
        - start.year * 12
        - start.month
        + 12
    )
    reference = shipment(past, month, keys)
    closed = shipment(past, month.where(past.order_at >= (start - 12).start_time), keys)
    pending = past[past.shipped_at.isna()]
    plan = pending.order_at + pd.to_timedelta(pending.scheduled_ship_days, unit="D")
    planned = shipment(
        pending,
        (plan.dt.to_period("M").astype(int) - start.ordinal).clip(lower=0),
        keys,
    )
    return {
        "keys": keys,
        "reference": reference,
        "removed": closed,
        "updated": closed + planned,
    }


def evaluate_dc(data, start):
    pred = open_orders(data, start)
    month = data.shipped_at.dt.to_period("M").astype(int) - start.ordinal
    y = shipment(data, month, pred["keys"])
    all_value = data.loc[month.between(0, 11), "line_amount"].sum()
    open_value = data.loc[
        month.between(0, 11) & (data.order_at < start.start_time), "line_amount"
    ].sum()
    return dict(
        **pred, y=y, open_share=open_value / y.sum(), outside=1 - y.sum() / all_value
    )


def run():
    files = [
        Path(__file__),
        DC,
        Path("data/canonical/online_retail_II.csv"),
        Path("docs/ASTRA_BULK_PROTOCOL.md"),
        *[
            Path(f"scripts/{s}.py")
            for s in (
                "astra_gbp",
                "repeat_gbp",
                "hurdle_gbp",
                "forward_gbp",
                "astra_report",
                "astra_iowa_data",
            )
        ],
    ]
    meta = {
        "files": {p.as_posix(): digest(p) for p in files},
        "params": PARAMS,
        "rounds": 75,
        "versions": [np.__version__, pd.__version__, xgb.__version__],
        "test": None,
        "GBP": {
            "id": "GBP-BULK-09",
            "train": "2009-12/2010-11",
            "validation": "2010-12/2011-11 seen",
            "features": "state, large bill shares, count, repeat, largest",
        },
        "DC": {
            "id": "DC-OPEN-10",
            "train": "prior 12 months plus pending",
            "validation": "2016-02..2017-02 starts seen",
            "features": "prior shipments and scheduled backlog",
        },
    }
    dest = (
        Path("artifacts/evaluations/astra/bulk")
        / hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()[:16]
    )
    dest.mkdir(parents=True, exist_ok=True)
    print(dest, flush=True)
    manifest = dest / "manifest.json"
    if not manifest.exists():
        manifest.write_text(
            json.dumps(dict(meta, created=datetime.now(UTC).isoformat()), indent=2)
        )
    dc = read_dc()
    gbp = read_sales()
    for key in [
        *pd.period_range("2016-02", periods=13, freq="M"),
        "product",
        "customer",
    ]:
        path = dest / f"{key}.npz"
        if not path.exists():
            t = time.perf_counter()
            result = (
                evaluate_gbp(gbp, key) if isinstance(key, str) else evaluate_dc(dc, key)
            )
            tmp = path.with_suffix(".tmp.npz")
            np.savez_compressed(tmp, seconds=time.perf_counter() - t, **result)
            tmp.replace(path)
    return dest


if __name__ == "__main__":
    run()
