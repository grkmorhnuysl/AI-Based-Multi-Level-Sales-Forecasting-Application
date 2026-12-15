"""Empirical central interval diagnostics for regular products only."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_catalog_data import load_catalog
from astra_iowa_data import digest
from astra_recurrence import MEAN, YEARS
from astra_recurrence_check import SOURCE, train

CAL = (2015, 2016, 2017)


def groups(past):
    if past.shape[1] < 12:
        raise ValueError("At least one year required")
    window = past[:, -12:]
    scale = np.maximum(1, np.nanmean(window, 1, keepdims=True))
    variable = np.nanstd(window, 1, keepdims=True) / scale >= 0.5
    return scale, variable * 3 + np.repeat(np.arange(3), [3, 3, 6])


def calibrate(archive):
    groups_all = []
    errors = []
    for year, z in archive.items():
        if year not in CAL:
            raise ValueError("Holdout unavailable for calibration")
        scale, g = groups(z["past"])
        errors.append(abs(z["y"] - z["p"]) / scale)
        groups_all.append(g)
    e = np.concatenate(errors)
    g = np.concatenate(groups_all)
    if not np.isfinite(e).all():
        raise ValueError("Unobserved calibration target")

    def upper(x):
        return np.quantile(x, 0.8, method="higher")

    pooled = upper(e)
    return {
        "pooled": np.repeat(pooled, 6),
        "grouped": np.array(
            [upper(e[g == k]) if (g == k).any() else pooled for k in range(6)]
        ),
    }


def bounds(past, p, quantiles):
    scale, g = groups(past)
    radius = scale * quantiles[g]
    return np.maximum(0, p - radius), p + radius


def run():
    panel, ids, hashes = load_catalog()
    files = [
        Path(__file__),
        Path("docs/ASTRA_INTERVAL_PROTOCOL.md"),
        SOURCE / "manifest.json",
        *[SOURCE / f"{year}.npz" for year in YEARS],
        *[
            Path(f"scripts/astra_{n}.py")
            for n in (
                "recurrence",
                "recurrence_check",
                "share",
                "catalog",
                "catalog_data",
                "iowa",
                "iowa_data",
                "repeat",
            )
        ],
    ]
    meta = {
        "id": "IA-INTERVAL-16",
        "source": hashes,
        "dataset": "Iowa USD",
        "train": "2012 to prior December",
        "calibration": CAL,
        "validation": YEARS,
        "test": None,
        "model": "repeat_tw",
        "features": "IA-RECURRENCE-15, CV>=0.5, lead band",
        "quantile": 0.8,
        "params": MEAN,
        "rounds": 80,
        "versions": [np.__version__, pd.__version__, xgb.__version__],
        "files": {p.as_posix(): digest(p) for p in files},
    }
    dest = (
        SOURCE
        / hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()[:16]
    )
    dest.mkdir(exist_ok=True)
    print(dest, flush=True)
    manifest = dest / "manifest.json"
    if not manifest.exists():
        manifest.write_text(
            json.dumps({**meta, "date": datetime.now(UTC).isoformat()}, indent=2)
        )
    archive = {}
    for year in CAL:
        path = dest / f"{year}.npz"
        if not path.exists():
            start = time.perf_counter()
            cut = 12 * (year - 2012)
            known = panel[3, :, :cut].any(1)
            h = panel[:, known, :cut]
            use, p = train(h, dest / f"verified-{year}.ubj")
            tmp = path.with_suffix(".tmp.npz")
            np.savez_compressed(
                tmp,
                ids=ids[known][use],
                past=h[0, use],
                y=panel[0, known, cut : cut + 12][use],
                p=p,
                seconds=time.perf_counter() - start,
            )
            tmp.replace(path)
        with np.load(path) as z:
            archive[year] = dict(z)
    quantiles = calibrate(archive)
    (dest / "quantiles.json").write_text(
        json.dumps({k: v.tolist() for k, v in quantiles.items()}, indent=2)
    )
    rows = []
    for year in YEARS:
        with np.load(SOURCE / f"{year}.npz") as z:
            take = z["take"]
            p = z["repeat_tw"][take]
            past = z["past"][take]
            outputs = {"ids": z["ids"][take], "p": p}
            for name, q in quantiles.items():
                low, high = bounds(past, p, q)
                outputs[name + "_low"] = low
                outputs[name + "_high"] = high
                y = z["actual"][take]
                width = high - low
                score = width + 10 * (np.maximum(0, low - y) + np.maximum(0, y - high))
                for label, s in [
                    ("all", slice(None)),
                    ("1-3", slice(3)),
                    ("4-6", slice(3, 6)),
                    ("7-12", slice(6, None)),
                ]:
                    rows.append(
                        {
                            "year": year,
                            "method": name,
                            "band": label,
                            "n": y[:, s].size,
                            "coverage": 100 * ((y >= low) & (y <= high))[:, s].mean(),
                            "width": width[:, s].mean(),
                            "score": score[:, s].mean(),
                            "above": 100 * (y > high)[:, s].mean(),
                        }
                    )
            tmp = dest / f"{year}.tmp.npz"
            np.savez_compressed(tmp, **outputs)
            tmp.replace(dest / f"{year}.npz")
    d = pd.DataFrame(rows)
    d.to_csv(dest / "intervals.csv", index=False)
    print(d[d.band == "all"].round(2).to_string(index=False))


if __name__ == "__main__":
    run()
