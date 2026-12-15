"""Historical order-day exposure for fixed-origin share forecasts."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
from astra_catalog_data import ROOT, load_catalog
from astra_catalog_report import report
from astra_pace_data import BASE, OUT, digest
from astra_recurrence_check import SOURCE, YEARS, budget
from astra_offset import CUTS

OFFSET = ROOT / "offset" / "04778d7f67f7c66d"
NAMES = ("repeat_tw", "weekday", "holiday")


def labels(days, holiday):
    dow = days.day_of_week.to_numpy()
    m, d = days.month, days.day
    special = (
        ((m == 1) & (d == 1))
        | ((m == 7) & (d == 4))
        | ((m == 12) & (d == 25))
        | ((m == 5) & (d >= 25) & (dow == 0))
        | ((m == 9) & (d <= 7) & (dow == 0))
        | ((m == 11) & (d >= 22) & (d <= 28) & (dow == 3))
    )
    return np.where(special & holiday, 7, dow)


def estimate(totals, daily, holiday):
    cut = len(totals)
    if cut < 36:
        raise ValueError("Three years required")
    dates = pd.date_range(BASE, periods=cut + 13, freq="MS")
    days = pd.date_range(dates[-49], dates[-1], inclusive="left")
    group = labels(days, holiday)
    n = (dates[cut] - days[0]).days
    month = (days.year - days[0].year) * 12 + days.month - days[0].month
    values = daily[(days[0] - BASE).days : (dates[cut] - BASE).days]
    if len(values) != n or not np.isfinite(values).all() or (values < 0).any():
        raise ValueError("Invalid daily series")
    mean = np.bincount(month[:n], weights=values) / np.bincount(month[:n])
    if (mean <= 0).any():
        raise ValueError("Missing month")
    ratio = values / mean[month[:n]]
    weights = np.bincount(group[:n], weights=ratio) / np.bincount(group[:n])
    exposure = np.bincount(month, weights=weights[group]).reshape(4, 12)
    history = totals[-36:].reshape(3, 12)
    level = history.sum(1) / exposure[:3].sum(1)
    profile = np.median(history / exposure[:3] / level[:, None], axis=0)
    growth = np.clip(history[-1].sum() / history[-2].sum() - 1, -0.2, 0.2)
    return level[-1] * profile * exposure[-1] * (1 + growth / 2), weights


def load_daily(hashes, paths, panel):
    buf = np.zeros((pd.Timestamp("2020-01-01") - BASE).days)
    for year, path in enumerate(paths, 2012):
        if digest(path) != path.with_suffix(".sha256").read_text():
            raise ValueError(path)
        with np.load(path) as z:
            if str(z["source"]) != hashes[year] or str(z["code"]) != digest(
                Path("scripts/astra_pace_data.py")
            ):
                raise ValueError("Wrong daily source")
            idx = z["day"]
            if not ((BASE + pd.to_timedelta(idx, unit="D")).year == year).all():
                raise ValueError(year)
            np.add.at(buf, idx, z["units"])
    months = (
        pd.Series(buf, index=pd.date_range(BASE, periods=len(buf))).resample("MS").sum()
    )
    np.testing.assert_allclose(months, panel[2, :, :96].sum(0))
    return buf


def run():
    panel, ids, hashes = load_catalog()
    key = digest(Path("scripts/astra_pace_data.py"))[:10]
    paths = [OUT / f"{y}-{key}.npz" for y in range(2012, 2020)]
    daily = load_daily(hashes, paths, panel)
    files = [
        Path(__file__),
        Path("docs/ASTRA_DAYS_PROTOCOL.md"),
        *paths,
        *[
            Path(f"scripts/astra_{n}.py")
            for n in (
                "share",
                "pace_data",
                "catalog",
                "catalog_data",
                "catalog_report",
                "iowa_data",
                "report",
                "compare",
                "recurrence_check",
                "offset",
            )
        ],
    ]
    origins = {12 * (y - 2012): SOURCE / f"{y}.npz" for y in YEARS}
    for c in CUTS:
        f = OFFSET / str(c) / "paths.npz"
        if digest(f) != json.loads((f.parent / "done.json").read_text())[str(f)]:
            raise ValueError(f)
        origins[c] = f
    meta = dict(
        id="IA-DAYS-24",
        dataset="Iowa USD",
        source=hashes,
        train="preceding 36 months",
        validation=list(origins),
        test=None,
        models=NAMES,
        features="weekday and pooled six holidays",
        seed=42,
        versions=[pd.__version__, np.__version__],
        files={str(f): digest(f) for f in [*files, *origins.values()]},
    )
    dest = (
        ROOT
        / "days"
        / hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()[:16]
    )
    dest.mkdir(parents=True, exist_ok=True)
    print(dest, flush=True)
    if not (dest / "manifest.json").exists():
        (dest / "manifest.json").write_text(
            json.dumps(dict(meta, date=datetime.now(UTC).isoformat()), indent=2)
        )
    rows = []
    for c, path in origins.items():
        name = str(c) if c % 12 else str(2012 + c // 12)
        target = dest / f"{name}.npz"
        done = target.with_suffix(".json")
        if not done.exists():
            start = time.perf_counter()
            seen = panel[3, :, :c].any(1)
            use = (panel[0, seen, c - 12 : c] > 0).sum(1) >= 9
            totals = np.nansum(panel[0, :, :c], 0)
            original = budget(totals)
            with np.load(path) as z:
                d = {k: z[k] for k in ("ids", "actual", "repeat_tw")}
                if not c % 12:
                    d.update(
                        {
                            k: z[k]
                            for k in (
                                "past",
                                "recent",
                                "core",
                                "unknown",
                                "launches",
                                "risk_mix",
                            )
                        }
                    )
                    np.testing.assert_array_equal(use, z["take"])
            np.testing.assert_array_equal(ids[seen], d["ids"])
            np.testing.assert_allclose(
                panel[0, seen, c : c + 12], d["actual"], atol=1e-6
            )
            for k in NAMES[1:]:
                revised, weights = estimate(totals, daily, k == "holiday")
                d[k] = d["repeat_tw"].copy()
                d[k][use] *= revised / original
                d[k + "_weights"] = weights
            np.savez_compressed(target, **d, seconds=time.perf_counter() - start)
            done.write_text(json.dumps(digest(target)))
        if digest(target) != json.loads(done.read_text()):
            raise ValueError(target)
        with np.load(target) as z:
            y = z["actual"]
            row = dict(cut=c, n=y.size, seconds=float(z["seconds"]))
            for k in NAMES:
                diff = z[k] - y
                row[k] = 100 * abs(diff).sum() / y.sum()
                row[k + "_sse"] = (diff**2).sum()
            row["delta"] = row["holiday"] - row["repeat_tw"]
            rows.append(row)
    frame = pd.DataFrame(rows)
    frame.to_csv(dest / "sensitivity.csv", index=False)
    print(frame[["cut", *NAMES, "delta"]].round(4).to_string(index=False))
    report(dest, (*NAMES, "risk_mix"))


if __name__ == "__main__":
    run()
