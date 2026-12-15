"""Fixed-origin cross-learning on UK first-sale value. No raw test reader."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_mmo_data import PANEL, digest
from astra_compare import segments
from astra_report import metrics
from astra_catalog_report import bootstrap

PARAM = dict(
    seed=42,
    eta=0.07,
    max_depth=4,
    nthread=2,
    tree_method="hist",
    objective="reg:tweedie",
    tweedie_variance_power=1.5,
)
NAMES = ("seasonal", "median", "revenue", "joint", "blend")
YEARS = range(2016, 2024)


def panel():
    audit = json.loads((PANEL.parent / "audit.json").read_text())
    if digest(PANEL) != audit["output"]:
        raise ValueError("Unexpected source")
    cells = pd.read_csv(PANEL, keep_default_na=False).set_index(
        ["species_code", "month"]
    )
    if not cells.index.is_unique or (cells.source_rows <= 0).any():
        raise ValueError("Cell identity")
    wide = cells.unstack(fill_value=0)
    if list(wide.revenue_gbp.columns) != list(
        pd.period_range("2012-01", periods=144, freq="M").astype(str)
    ):
        raise ValueError("Development window changed")
    a = np.stack(
        [
            wide[k].to_numpy(float)
            for k in ("revenue_gbp", "landed_tonnes", "source_rows")
        ]
    )
    if not np.isfinite(a).all() or (a[0] < 0).any():
        raise ValueError("Invalid aggregate")
    return a, wide.index.to_numpy(str)


def cohort(a):
    return (a[2, :, 0] > 0) & ((a[0, :, :12] > 0).sum(1) >= 6)


def design(h):
    cash, tons, rows = h[:, :, -24:]
    scale = np.maximum(1, np.maximum(cash[:, -12:].mean(1), cash.mean(1)))
    unit = np.divide(cash, tons, out=np.zeros_like(cash), where=tons > 0)
    step = np.arange(12)
    angle = (step + h.shape[2]) * np.pi / 6
    features = [
        np.broadcast_to(v, (len(scale), 12))
        for v in (step, np.sin(angle), np.cos(angle))
    ]

    def add(v):
        features.append(np.broadcast_to(v[:, None], (len(scale), 12)))

    add(np.log(scale))
    for i, field in enumerate((cash, tons, unit)):
        if i == 1:
            width = len(features)
        z = field / np.maximum(1e-9, field.mean(1, keepdims=True))
        features.extend([z[:, -12:], z[:, :12], z.reshape(len(z), 2, 12).mean(1)])
        for n in (1, 3, 6, 12):
            add(z[:, -n:].mean(1))
        add(z.std(1))
        add((field[:, -12:] > 0).sum(1))
        add(np.log1p(field.mean(1)))
        if i == 0:
            add((rows[:, -12:] > 0).sum(1))
    return np.stack(features, axis=2).astype("float32"), scale, width


def forecast(a, cut, folder):
    if not 36 <= cut <= a.shape[-1]:
        raise ValueError("Need at least three years")
    h = a[:, :, :cut]
    use = cohort(h)
    rows = []
    for t in range(24, cut, 3):
        known = h[2, :, :t].any(1)
        x, w, _ = design(h[:, known, :t])
        y = h[0, known, t : t + 12] / w[:, None]
        rows.append(
            (
                x[:, : y.shape[1]].reshape(-1, x.shape[2]),
                y.ravel(),
                np.repeat(w, y.shape[1]),
            )
        )
    x, y, w = [np.concatenate(k) for k in zip(*rows, strict=True)]
    q, s, width = design(h[:, use])
    out = dict(
        seasonal=h[0, use, -12:].copy(),
        median=np.median(h[0, use, -36:].reshape(-1, 3, 12), axis=1),
    )
    for name, k in (("revenue", width), ("joint", q.shape[2])):
        dm = xgb.QuantileDMatrix(x[:, :k], label=y, weight=w / w.mean(), nthread=2)
        model = xgb.train(PARAM, dm, 80)
        model.save_model(folder / f"{name}.ubj")
        out[name] = (
            model.inplace_predict(q[:, :, :k].reshape(-1, k)).reshape(-1, 12)
            * s[:, None]
        )
    out["blend"] = (out["joint"] + out["median"]) / 2
    return use, out


def run():
    a, ids = panel()
    files = [
        PANEL,
        Path(__file__),
        Path("docs/ASTRA_MMO_PROTOCOL.md"),
        Path("docs/ASTRA_MMO_MODEL_PROTOCOL.md"),
        *[
            Path(f"scripts/astra_{k}.py")
            for k in ("mmo_data", "compare", "catalog_report", "report")
        ],
    ]
    meta = dict(
        id="UK-MMO-02",
        dataset="uk-mmo-fdi-gbp",
        train="2012 to prior December",
        validation=list(YEARS),
        test=None,
        params=PARAM,
        rounds=80,
        features="monthly cash, tonnes, value per tonne, activity",
        models=NAMES,
        versions=[np.__version__, pd.__version__, xgb.__version__],
        files={str(p): digest(p) for p in files},
    )
    dest = (
        Path("artifacts/evaluations/astra/uk-mmo")
        / hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()[:16]
    )
    dest.mkdir(parents=True, exist_ok=True)
    print(dest)
    if not (dest / "manifest.json").exists():
        (dest / "manifest.json").write_text(
            json.dumps(dict(meta, date=datetime.now(UTC).isoformat()), indent=2)
        )
    rows = []
    frames = []
    for year in YEARS:
        cut = (year - 2012) * 12
        folder = dest / str(year)
        folder.mkdir(exist_ok=True)
        done = folder / "done.json"
        target = folder / "paths.npz"
        if not done.exists():
            start = time.perf_counter()
            m, p = forecast(a, cut, folder)
            np.savez_compressed(
                target,
                ids=ids[m],
                actual=a[0, m, cut : cut + 12],
                observed=a[2, m, cut : cut + 12] > 0,
                seconds=time.perf_counter() - start,
                **p,
            )
            done.write_text(
                json.dumps({str(k): digest(k) for k in [target, *folder.glob("*.ubj")]})
            )
        for f, sha in json.loads(done.read_text()).items():
            if digest(Path(f)) != sha:
                raise ValueError(f)
        with np.load(target) as z:
            d = dict(z)
        m = cohort(a[:, :, :cut])
        np.testing.assert_array_equal(ids[m], d["ids"])
        d.update(core=np.ones(m.sum(), bool), recent=np.zeros(m.sum(), bool))
        frames.append(d)
        past = a[0, m, :cut]
        diff = past[:, 12:] - past[:, :-12]
        scale = abs(diff).mean(1)
        ok = scale > 0
        y = d["actual"]
        for name in NAMES:
            p = d[name]
            err = abs(p - y)
            row = dict(
                year=year,
                model=name,
                seconds=float(d["seconds"]),
                coverage=y.sum() / a[0, :, cut : cut + 12].sum(),
                **metrics(y, p),
                ae=err.sum(),
                se=(err**2).sum(),
                net=(p - y).sum(),
                sales=y.sum(),
                mase=(err[ok].mean(1) / scale[ok]).mean(),
                rmsse=np.sqrt((err[ok] ** 2).mean(1) / (diff[ok] ** 2).mean(1)).mean(),
            )
            for k, b in segments(past[:, -12:], False).items():
                row[k] = err[b].sum()
            for k, sl in zip(
                ("h13", "h46", "h712"),
                [slice(3), slice(3, 6), slice(6, None)],
                strict=True,
            ):
                row[k] = metrics(y[:, sl], p[:, sl])["wape"]
            rows.append(row)
    df = pd.DataFrame(rows)
    df.to_csv(dest / "origins.csv", index=False)
    ci = bootstrap(frames, "known", NAMES)
    board = []
    for i, name in enumerate(NAMES):
        g = df[df.model == name]
        ref = df[df.model == "seasonal"]
        board.append(
            dict(
                model=name,
                avg=g.wape.mean(),
                passes=(g.wape <= 30).sum(),
                worst=g.wape.max(),
                sd=g.wape.std(ddof=0),
                bias=100 * g.net.sum() / g.sales.sum(),
                mae=g.ae.sum() / g.n.sum(),
                rmse=np.sqrt(g.se.sum() / g.n.sum()),
                gain=100 * (1 - g.ae.sum() / ref.ae.sum()),
                high=100 * (g.high.sum() / ref.high.sum() - 1),
                sparse=100 * (g["sparse"].sum() / ref["sparse"].sum() - 1)
                if ref["sparse"].sum()
                else None,
                lo=ci[0, i],
                hi=ci[1, i],
            )
        )
    result = pd.DataFrame(board)
    result.to_csv(dest / "board.csv", index=False)
    print(m.sum(), result.round(2).to_string(index=False))
    print(df.pivot(index="year", columns="model", values="wape").round(2))


if __name__ == "__main__":
    run()
