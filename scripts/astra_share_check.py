"""Reconstruct historical share labels and check persisted boosters."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_catalog_data import ROOT, load_catalog
from astra_catalog_report import report
from astra_iowa_data import digest
from astra_repeat import MEAN
from astra_report import metrics
from astra_share import SQUARE, YEARS, design

SOURCE = ROOT / "share" / "d647b5dd44811b4a"
NAMES = ("risk_mix", "share_mean", "amount_mean", "tweedie", "seasonal")


def replay(h, year, dest):
    company = np.nansum(h[0], axis=0)
    examples = []
    for end in range(24, len(company), 3):
        use, x, s, level = design(h[:, :, :end])
        i, j = np.where(np.isfinite(h[0, use, end : end + 12]))
        amount = h[0, use][i, end + j]
        rel = (amount / company[end + j]) / level[i]
        examples.append((x[i, j], amount / s[i], rel, s[i]))
    features, amt, rel, w = [np.concatenate(v) for v in zip(*examples, strict=True)]
    del examples
    mask, q, scale, level = design(h)
    dates = pd.date_range("2012-01-01", periods=h.shape[2] + 12, freq="MS")
    days = np.array([len(pd.bdate_range(m, m + pd.offsets.MonthEnd())) for m in dates])
    past = company[-36:].reshape(3, 12)
    rate = past.sum(1) / days[-48:-12].reshape(3, 12).sum(1)
    adjusted = past / days[-48:-12].reshape(3, 12) / rate[:, None]
    growth = np.clip(past[2].sum() / past[1].sum() - 1, -0.2, 0.2)
    total = np.median(adjusted, 0) * rate[2] * days[-12:] * (1 + 0.5 * growth)
    pred = {}
    times = {}
    for name, label, params in [
        ("share_mean", rel, SQUARE),
        ("amount_mean", amt, SQUARE),
        ("tweedie", rel, MEAN),
    ]:
        start = time.perf_counter()
        dm = xgb.QuantileDMatrix(
            features, label=label, weight=w / np.mean(w), nthread=2
        )
        model = xgb.train(params, dm, 80)
        path = dest / f"{year}-{name}.ubj"
        model.save_model(path)
        check = xgb.Booster()
        check.load_model(path)
        check.set_param({"nthread": 2})
        mid = time.perf_counter()
        raw = check.inplace_predict(q.reshape(-1, q.shape[-1]))
        times[name] = [mid - start, time.perf_counter() - mid]
        y = np.maximum(raw.reshape(-1, 12), 0)
        pred[name] = (
            y * scale[:, None] if name == "amount_mean" else y * level[:, None] * total
        )
    return mask, pred, total, times


def diagnose(dest, panel):
    stats = []
    errors = []
    for year in YEARS:
        with np.load(dest / f"{year}.npz") as f:
            d = dict(f)
        y = d["actual"]
        base = d["risk_mix"]
        cut = 12 * (year - 2012)
        truth = panel[0, :, cut : cut + 12].sum(0)
        np.testing.assert_allclose(truth.sum(), y.sum() + d["unknown"])
        high = np.argsort(-d["past"][:, -12:].sum(1), kind="stable")[:10]
        rest = np.ones(len(y), bool)
        rest[high] = False
        for method in ("risk_mix", "share", "share_mean", "amount_mean", "tweedie"):
            p = d[method]
            oracle = p.copy()
            if method in ("share", "share_mean", "tweedie"):
                oracle[d["take"]] *= truth / d["budget"]
            delta = ((p - y) ** 2 - (base - y) ** 2).sum(1)
            stats.append(
                {
                    "year": year,
                    "model": method,
                    "without10": metrics(y[rest], p[rest])["wape"],
                    "without10_rmse": metrics(y[rest], p[rest])["rmse"],
                    "true_total_wape": metrics(y, oracle)["wape"]
                    if method in ("share", "share_mean", "tweedie")
                    else np.nan,
                    "se_change": delta.sum(),
                    "largest": delta.max(),
                    "top10_se": delta[high].sum(),
                    "budget_bias": 100 * (d["budget"].sum() / truth.sum() - 1),
                    "budget_wape": metrics(truth, d["budget"])["wape"],
                }
            )
        errors.append(np.stack([d[k] - y for k in NAMES]))
    pd.DataFrame(stats).to_csv(dest / "diagnostics.csv", index=False)
    for idx, year in enumerate(YEARS):
        e = np.concatenate([v for i, v in enumerate(errors) if i != idx], axis=1)
        print("omit", year, np.sqrt(np.mean(e * e, axis=(1, 2))))


def run():
    panel, ids, hashes = load_catalog()
    files = [
        Path(__file__),
        Path("docs/ASTRA_SHARE_CHECK_PROTOCOL.md"),
        SOURCE / "manifest.json",
        *[SOURCE / f"{y}.npz" for y in YEARS],
        *[
            Path(f"scripts/astra_{k}.py")
            for k in (
                "share",
                "catalog_data",
                "catalog",
                "iowa",
                "repeat",
                "catalog_report",
                "compare",
                "report",
                "iowa_data",
            )
        ],
    ]
    meta = {
        "id": "IA-CHECK-14",
        "source": hashes,
        "dataset": "Iowa USD",
        "models": NAMES,
        "params": [MEAN, SQUARE],
        "features": "IA-SHARE-13",
        "rounds": 80,
        "train": "2012 through prior December",
        "validation": YEARS,
        "test": None,
        "versions": [np.__version__, pd.__version__, xgb.__version__],
        "files": {p.as_posix(): digest(p) for p in files},
    }
    dest = (
        ROOT
        / "share"
        / hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()[:16]
    )
    dest.mkdir(exist_ok=True)
    print(dest, flush=True)
    manifest = dest / "manifest.json"
    if not manifest.exists():
        manifest.write_text(
            json.dumps({**meta, "date": datetime.now(UTC).isoformat()}, indent=2)
        )
    for year in YEARS:
        target = dest / f"{year}.npz"
        if target.exists():
            continue
        start = time.perf_counter()
        h = panel[:, :, : 12 * (year - 2012)]
        use, pred, total, times = replay(h, year, dest)
        with np.load(SOURCE / target.name) as f:
            d = dict(f)
        np.testing.assert_array_equal(ids[use], d["ids"][d["take"]])
        np.testing.assert_allclose(total, d["budget"], rtol=1e-12)
        for name, p in pred.items():
            final = d["risk_mix"].copy()
            final[d["take"]] = p
            if name == "share_mean":
                np.testing.assert_allclose(final, d[name], rtol=1e-12, atol=1e-8)
            d[name] = final
        d.update(seconds=time.perf_counter() - start, times=json.dumps(times))
        tmp = target.with_suffix(".tmp.npz")
        np.savez_compressed(tmp, **d)
        tmp.replace(target)
        print(year, flush=True)
    diagnose(dest, panel)
    report(dest, NAMES)


if __name__ == "__main__":
    run()
