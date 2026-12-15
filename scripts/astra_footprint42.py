"""Forecast store coverage from past records and keep oracle accounting separate."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
from astra_cereal_matched import evaluate
from astra_store40 import (
    DIGEST,
    PHASE,
    PREV,
    ROOT,
    calendar,
    cohort,
    digest,
    panel,
    read_shop,
    starts,
)


def history_adjustment(code, p):
    seen = code >= 0
    counts = seen.sum(2)
    index = np.sort(np.where(counts > 0, np.arange(code.shape[1]), -1), axis=1)[:, -26:]
    if index.shape[1] != 26 or (index < 0).any():
        raise ValueError("Need 26 observed weeks")
    recent = np.take_along_axis(counts, index, axis=1)
    shops = seen[np.arange(len(seen))[:, None], index].any(1)
    base = recent.mean(1)
    return p * (recent[:, -6:].mean(1) / base)[:, None], base, shops


def diagnostic(code, cash, dates, months, y, p, base, shops):
    count = (code >= 0).sum(2)
    count_avg = np.column_stack([count[:, dates == t].mean(1) for t in months])
    oracle = p * count_avg / base[:, None]
    new = np.where(shops[:, None, :], 0, cash).sum(2, dtype=float)
    income = np.column_stack([new[:, dates == m].sum(1) for m in months])
    eligible = np.isfinite(y)
    overlap = np.minimum(np.maximum(y - p, 0), income)
    return {
        "total": np.nansum(y),
        "abs": np.nansum(abs(y - oracle)),
        "error": np.nansum(oracle - y),
        "new": income[eligible].sum(),
        "overlap": np.nansum(overlap),
        "short": np.nansum(np.maximum(y - p, 0)),
    }


def run():
    files = [
        Path(__file__),
        Path("docs/ASTRA_FOOTPRINT_PROTOCOL.md"),
        PHASE / "audit.json",
        Path("scripts/astra_store40.py"),
        Path("scripts/astra_plan31.py"),
    ]
    cfg = {
        "id": "CER-FOOTPRINT-42",
        "source": DIGEST,
        "sha": {str(f): digest(f) for f in files},
        "recent": 6,
        "window": 26,
        "seed": 42,
        "test": None,
    }
    dest = (
        ROOT / "footprint42" / hashlib.sha256(json.dumps(cfg).encode()).hexdigest()[:16]
    )
    dest.mkdir(parents=True, exist_ok=True)
    print(dest, flush=True)
    audit = json.loads((PHASE / "audit.json").read_text())["files"]
    meta = dest / "manifest.json"
    if not meta.exists():
        meta.write_text(
            json.dumps({**cfg, "date": datetime.now(UTC).isoformat()}, indent=2)
        )
    data, ids = panel()
    mask = cohort(data)
    code, cash = read_shop(ids)
    code, cash = code[mask], cash[mask]
    dates = calendar(code.shape[1])
    rows = []
    for _, months in starts():
        if len(months) != 12:
            continue
        m = months[0]
        name = f"{m}.npz"
        for f in (PHASE / name, PREV / name):
            if digest(f) != audit[str(f)]:
                raise ValueError(f)
        with np.load(PHASE / name) as ph:
            np.testing.assert_array_equal(ph["ids"], ids[mask])
            p = ph["own"]
            start = time.perf_counter()
            pred, base, shops = history_adjustment(code[:, dates < m], p)
            if not (dest / name).exists():
                np.savez_compressed(
                    dest / "tmp.npz",
                    own=p,
                    own_p=ph["own_p"],
                    ids=ids[mask],
                    threshold=ph["threshold"],
                    reach=pred,
                    reach_p=ph["own_p"],
                    seconds=time.perf_counter() - start,
                )
                (dest / "tmp.npz").replace(dest / name)
            with np.load(dest / name) as saved:
                np.testing.assert_array_equal(pred, saved["reach"])
        with np.load(PREV / name) as prev:
            rows.append(
                {
                    "start": str(m),
                    **diagnostic(
                        code, cash, dates, months, prev["actual"], p, base, shops
                    ),
                }
            )
    df = pd.DataFrame(rows)
    df["wape"] = 100 * df["abs"] / df.total
    df.to_csv(dest / "diagnostic_only.csv", index=False)
    print(
        "oracle",
        df.wape.mean(),
        (df.wape <= 30).sum(),
        "bias",
        100 * df.error.sum() / df.total.sum(),
        "new %",
        100 * df.new.sum() / df.total.sum(),
        "overlap %",
        100 * df.overlap.sum() / df.short.sum(),
    )
    evaluate(dest, ["reach"])


if __name__ == "__main__":
    run()
