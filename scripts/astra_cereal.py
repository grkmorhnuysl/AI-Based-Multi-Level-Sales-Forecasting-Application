"""CER-DIST-01. Forecasting receives only closed weeks and a calendar."""

import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from cereal_benchmark import DIGEST
from cereal_pace import issue as pace
from cereal_signals import issue, signals
from cereal_stability import starts
from cereal_stores import calendar, cohort, monthly, store_panel, trailing

ROOT = Path("artifacts/evaluations/astra")
COMMON = dict(seed=42, nthread=2, min_child_weight=40, tree_method="hist")
FOREST = dict(
    **COMMON,
    max_depth=6,
    num_parallel_tree=48,
    subsample=0.75,
    colsample_bynode=0.75,
    eta=1,
    objective="reg:squarederror",
)
DIRECT = dict(
    **COMMON, max_depth=3, eta=0.06, objective="reg:quantileerror", quantile_alpha=0.55
)
GRID = np.r_[0.0, np.geomspace(0.001, 1000, 701)]


def features(h, start):
    """Scale using observed weeks. Peer alignment always uses calendar weeks."""
    f, trim = signals(h)
    cash, promo = trailing(h, 26)[:2]
    level = np.median(cash, axis=1)
    scale = np.maximum(1.0, np.maximum(trim, 0.25 * cash.mean(1)))
    event = cash > 1.5 * level[:, None]
    recent = h[0, :, -52:]
    seen = np.isfinite(recent)
    local = np.column_stack(
        [
            f,
            level / scale,
            np.log1p(scale),
            event.mean(1),
            np.where(event.any(1), event[:, ::-1].argmax(1), 26),
            (cash * event).sum(1) / np.maximum(1, event.sum(1)) / scale,
            (cash == 0).mean(1),
            seen.mean(1),
            np.where(seen.any(1), seen[:, ::-1].argmax(1), recent.shape[1]),
            (promo[:, -4:].sum(1) / np.maximum(1, cash[:, -4:].sum(1))),
        ]
    )
    z = np.log1p(np.nan_to_num(recent) / scale[:, None])
    z -= seen * (z.sum(1) / np.maximum(1, seen.sum(1)))[:, None]
    z /= np.maximum(1e-6, np.linalg.norm(z, axis=1))[:, None]
    corr = z @ z.T
    np.fill_diagonal(corr, 0)
    peers = []
    for sign in (1, -1):
        w = np.maximum(0, sign * corr - 0.25) ** 2
        strength = w.sum(1)
        w /= np.maximum(1e-9, strength[:, None])
        peers.extend(
            [
                strength,
                w @ local[:, 2],
                w @ local[:, -1],
                w @ event.mean(1),
                w @ (cash[:, -4:].mean(1) / scale),
            ]
        )
    dates = calendar(h.shape[-1])
    blocks = []
    for lead in range(12):
        target = start + lead
        width = (pd.date_range(target.start_time, target.end_time, freq="W-WED")).size
        prior = h[0][:, dates == target - 12]
        lag = (
            prior.mean(1) / scale
            if prior.shape[1] >= 4
            else np.full(len(scale), np.nan)
        )
        phase = target.month * np.pi / 6
        blocks.append(
            np.column_stack(
                [
                    np.tile([lead, width], (len(scale), 1)),
                    local,
                    *peers,
                    lag,
                    np.tile([np.sin(phase), np.cos(phase)], (len(scale), 1)),
                ]
            )
        )
    return np.stack(blocks, axis=1), scale, level, local.shape[1] + 2


def design(history, start, cache):
    dates = calendar(history.shape[-1])
    rows = []
    for origin in pd.period_range(dates[0] + 1, start, freq="M"):
        before = history[:, :, dates < origin]
        valid = np.isfinite(before[0]).sum(1) >= 26
        if not valid.any():
            continue
        if origin not in cache:
            cache[origin] = features(before[:, valid], origin)
        x, scale, level, k = cache[origin]
        if origin == start:
            if not valid.all():
                raise ValueError("Incomplete cohort")
            break
        for j in range(min(12, start.ordinal - origin.ordinal)):
            period = history[:2, valid][:, :, dates == origin + j]
            cash, promo = period.mean(2)
            ok = np.isfinite(cash)
            if ok.any():
                rows.append(
                    (
                        x[ok, j],
                        cash[ok] / scale[ok],
                        scale[ok],
                        (promo[ok] >= 0.25 * cash[ok]) & (cash[ok] > 0),
                        cash[ok] > 1.5 * level[ok],
                        level[ok] > 0,
                    )
                )
    return [np.concatenate(col) for col in zip(*rows, strict=True)], x, scale, level, k


def distribution(train, test, y, weight):
    """Average within-leaf empirical CDFs, using a log-spaced histogram."""
    dm = xgb.DMatrix(train, label=np.log1p(y), weight=weight, nthread=2)
    model = xgb.train(FOREST, dm, 1)
    leaves = model.predict(dm, pred_leaf=True).astype(int)
    query = model.predict(xgb.DMatrix(test, nthread=2), pred_leaf=True).astype(int)
    bins = np.searchsorted((GRID[1:] + GRID[:-1]) / 2, y)
    result = np.zeros((len(test), len(GRID)))
    for a, b in zip(leaves.T, query.T, strict=True):
        hist = np.bincount(
            a * len(GRID) + bins, weights=weight, minlength=(a.max() + 1) * len(GRID)
        ).reshape(-1, len(GRID))
        hist /= np.maximum(1e-12, hist.sum(1, keepdims=True))
        result += hist[b]
    return np.cumsum(result / leaves.shape[1], axis=1)


def quantile(cdf, q):
    return GRID[(cdf >= q).argmax(1)]


def forecast(panel, months, cache=None):
    history = panel[:, :, calendar(panel.shape[-1]) < months[0]]
    data, x, scale, level, k = design(
        history, months[0], {} if cache is None else cache
    )
    train, y, s, campaign, spike, eligible = data
    weight = np.sqrt(s)
    weight /= weight.mean()
    test = x.reshape(-1, x.shape[-1])
    multiplier = scale[:, None] * x[:, :, 1]

    def amount(r):
        return r.reshape(multiplier.shape) * multiplier

    local = distribution(train[:, :k], test[:, :k], y, weight)
    peer = distribution(train, test, y, weight)
    dm = xgb.DMatrix(train, label=y, weight=weight, nthread=2)
    direct = xgb.train(DIRECT, dm, 60)
    models = dict(
        local50=amount(quantile(local, 0.5)),
        peer50=amount(quantile(peer, 0.5)),
        peer55=amount(quantile(peer, 0.55)),
        direct=amount(np.maximum(0, direct.inplace_predict(test))),
    )
    threshold = level[:, None] * 1.5 * x[:, :, 1]
    idx = np.searchsorted(GRID, (threshold / multiplier).ravel(), side="right") - 1
    p = 1 - peer[np.arange(len(test)), idx]
    aux = dict(
        lower=amount(quantile(peer, 0.1)),
        upper=amount(quantile(peer, 0.9)),
        threshold=threshold,
        prob=p.reshape(multiplier.shape),
        prior=spike[eligible].mean(),
        scale=multiplier,
    )
    for name, flag in [("campaign", campaign), ("event", spike)]:
        mask = eligible if name == "event" else np.ones(len(y), bool)
        aux[name] = np.array([np.median(y[mask & (flag == b)]) for b in (False, True)])
    # Legacy methods require calendar length. Mask every future channel physically.
    safe = np.pad(
        history, ((0, 0), (0, 0), (0, int(x[0, :, 1].sum()))), constant_values=np.nan
    )
    baseline = issue(safe, months)
    prior_year, _ = monthly(history[0], months - 12)
    models.update(
        middle=baseline["middle"],
        promo=pace(safe[:4], months)["promo"],
        seasonal=np.where(np.isfinite(prior_year), prior_year, baseline["trim"]),
    )
    return models, aux


def run():
    files = [
        Path(__file__),
        *sorted(Path("scripts").glob("cereal_*.py")),
        Path("scripts/hurdle_gbp.py"),
        Path("docs/ASTRA_RESEARCH_PLAN.md"),
    ]
    config = dict(
        id="CER-DIST-01",
        dataset="Dominicks WCER USD",
        sha256=DIGEST,
        forest=FOREST,
        direct=DIRECT,
        rounds=60,
        versions=[sys.version, np.__version__, pd.__version__, xgb.__version__],
        files={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        train="1989-09 through month before origin",
        validation=[str(m[0]) for _, m in starts() if len(m) == 12],
        test=None,
        features="features() in astra_cereal.py",
        reference="middle",
    )
    dest = (
        ROOT
        / hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()[:16]
    )
    dest.mkdir(parents=True, exist_ok=True)
    print(dest, flush=True)
    manifest = dest / "manifest.json"
    if not manifest.exists():
        manifest.write_text(
            json.dumps(
                dict(config, date=datetime.now(timezone.utc).isoformat()), indent=2
            )
        )
    raw = store_panel()
    panel = raw[:, cohort(raw)]
    assert panel.shape == (6, 194, 399)
    cache = {}
    for group, months in starts():
        if len(months) != 12:
            continue
        path = dest / f"{months[0]}.npz"
        if path.exists():
            with np.load(path) as previous:
                for key in previous.files:
                    previous[key]
            continue
        t = time.perf_counter()
        models, aux = forecast(panel, months, cache)
        elapsed = time.perf_counter() - t
        if any(
            v.shape != (194, 12) or not np.isfinite(v).all() or (v < 0).any()
            for v in models.values()
        ):
            raise ValueError("Invalid prediction")
        actual, _ = monthly(panel[0], months)
        promo, _ = monthly(panel[1], months)
        past, _ = monthly(panel[0], pd.period_range("1989-10", months[0] - 1, freq="M"))
        h = panel[0][:, calendar(399) < months[0]][:, -52:]
        temp = path.with_suffix(".tmp.npz")
        np.savez_compressed(
            temp,
            **models,
            **aux,
            actual=actual,
            marked=promo,
            past=past,
            h=h,
            seconds=elapsed,
            group=group,
        )
        temp.replace(path)
        print(months[0], round(elapsed, 2), flush=True)


if __name__ == "__main__":
    run()
