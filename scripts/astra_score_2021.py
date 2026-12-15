"""Single evaluation of the locked 2021 Iowa issue. No model fitting."""

import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from astra_catalog_report import bootstrap
from astra_compare import segments
from astra_iowa_data import RAW, digest
from astra_report import metrics

ROOT = Path("artifacts/evaluations/astra/iowa/catalog/lock17")
NAMES = ("risk_mix", "repeat_tw", "seasonal")


def seal():
    paths = [
        ROOT / "lock.json",
        Path(__file__),
        *[
            Path(f"scripts/astra_{k}.py")
            for k in ("catalog_report", "compare", "report")
        ],
    ]
    record = {p.as_posix(): digest(p) for p in paths}
    with (ROOT / "seal.json").open("x") as f:
        json.dump({"date": datetime.now(UTC).isoformat(), "files": record}, f, indent=2)
    print(digest(ROOT / "seal.json"))


def verify():
    for path in [ROOT / "seal.json", ROOT / "lock.json"]:
        for name, sha in json.loads(path.read_text())["files"].items():
            if digest(Path(name)) != sha:
                raise ValueError(f"Broken lock: {name}")


def ledger(path):
    seen = {}
    duplicates = 0
    with ZipFile(path) as z:
        names = [k for k in z.namelist() if k.endswith(".csv")]
        for name in names:
            with z.open(name) as f:
                if f.readline().split(b",")[0] != b"invoice_id":
                    raise ValueError("Invoice key required")
                for line in f:
                    key = line.split(b",", 1)[0]
                    if not key.startswith(b"INV-"):
                        raise ValueError("Unexpected invoice format")
                    sha = hashlib.sha256(line.rstrip(b"\r\n")).digest()
                    if key in seen:
                        if seen[key] != sha:
                            raise ValueError("Conflicting invoice rows")
                        duplicates += 1
                    seen[key] = sha
        count = len(seen)
        del seen
        cols = [
            "invoice_id",
            "item_no",
            "store_no",
            "ordered_on",
            "sales_dollars",
            "sales_bottles",
        ]
        frames = []
        for name in names:
            with z.open(name) as f:
                frames.append(
                    pd.read_csv(
                        f,
                        encoding="latin1",
                        usecols=cols,
                        dtype={k: str for k in cols[:4]},
                    )
                )
    frame = pd.concat(frames, ignore_index=True).drop_duplicates("invoice_id")
    if (
        len(frame) != count
        or frame.isna().any().any()
        or any(frame[c].str.strip().eq("").any() for c in cols[:4])
    ):
        raise ValueError("Missing or conflicting ledger fields")
    dates = pd.to_datetime(frame.ordered_on, format="%Y-%m-%d")
    days = dates.groupby(dates.dt.month).nunique()
    if len(days) != 12 or min(days) < 15 or not dates.dt.year.eq(2021).all():
        raise ValueError("Incomplete target period")
    cents = frame.sales_dollars * 100
    if not np.isfinite(cents).all() or (abs(cents - cents.round()) > 1e-5).any():
        raise ValueError("Amount integrity failure")
    frame["cents"] = cents.round().astype("int64")
    values = (
        frame.groupby(["item_no", dates.dt.month])
        .cents.sum()
        .unstack(fill_value=0)
        .reindex(columns=range(1, 13))
    )
    if values.isna().any().any() or values.to_numpy().sum() != frame.cents.sum():
        raise ValueError("Ledger reconciliation")
    return values / 100, {
        "days": days.tolist(),
        "rows": count,
        "duplicates": duplicates,
        "negative": int((cents < 0).sum()),
        "parts": names,
        "total": float(frame.cents.sum() / 100),
    }


def score():
    verify()
    archive = RAW / "2021.zip"
    with np.load(ROOT / "issue.npz") as z:
        d = dict(z)
    table, audit = ledger(archive)
    y = table.reindex(d["ids"], fill_value=0).to_numpy()
    d["actual"] = y
    # Shared bootstrap constructs all masks. No recent/older split is scored.
    d["recent"] = np.zeros(len(y), dtype=bool)
    unknown = table.loc[~table.index.isin(d["ids"])]
    a = d["active"]
    audit.update(
        sha=digest(archive),
        coverage=y.sum() / audit["total"],
        unknown=len(unknown),
        unknown_usd=unknown.to_numpy().sum(),
        interval_coverage=((y[a] >= d["low"]) & (y[a] <= d["high"])).mean(),
        width=(d["high"] - d["low"]).mean(),
        above=(y[a] > d["high"]).mean(),
        date=datetime.now(UTC).isoformat(),
    )
    rows = []
    for group, mask in {
        "known": np.ones(len(y), bool),
        "core": d["core"],
        "added": ~d["core"],
        "active": a,
        "other": ~a,
    }.items():
        past = d["past"][mask]
        seg = segments(past[:, -12:], True)
        diff = past[:, 12:] - past[:, :-12]
        scale = np.nanmean(abs(diff), 1)
        squared = np.nanmean(diff**2, 1)
        ok = scale > 0
        actual = y[mask]
        for key in NAMES:
            p = d[key][mask]
            e = p - actual
            record = {
                "group": group,
                "model": key,
                "items": int(mask.sum()),
                **metrics(actual, p),
                "mase": (abs(e[ok]).mean(1) / scale[ok]).mean(),
                "rmsse": np.sqrt((e[ok] ** 2).mean(1) / squared[ok]).mean(),
                "scaled": int(ok.sum()),
            }
            for label, sub in seg.items():
                record[label] = metrics(actual[sub], p[sub])["mae"]
            for label, s in [
                ("h13", slice(3)),
                ("h46", slice(3, 6)),
                ("h712", slice(6, None)),
            ]:
                record[label] = metrics(actual[:, s], p[:, s])["wape"]
            if group == "known":
                record["all_wape"] = (
                    100
                    * (abs(e).sum() + abs(unknown.to_numpy()).sum())
                    / audit["total"]
                )
            rows.append(record)
    for g in ("known", "core", "added"):
        audit[g] = bootstrap([d], g, NAMES)[:, 1].tolist()
    result = pd.DataFrame(rows)
    result.to_csv(ROOT / "scores.csv", index=False)
    np.savez_compressed(ROOT / "actual.npz", ids=d["ids"], actual=y)
    (ROOT / "audit.json").write_text(json.dumps(audit, indent=2))
    print(audit)
    print(result.round(3).to_string(index=False))


if __name__ == "__main__":
    if sys.argv[1:] == ["seal"]:
        seal()
    elif sys.argv[1:] == ["score"]:
        score()
    else:
        raise ValueError("Choose seal or score")
