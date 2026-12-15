"""One-shot assessment on 2024 only. Never parse held-out 2025 numeric fields."""

import csv
import json
import sys
from collections import defaultdict
from datetime import datetime, UTC
from decimal import Decimal
from pathlib import Path

import numpy as np
from astra_mmo import panel, forecast, metrics, digest, segments
from astra_mmo_data import ROOT, SOURCES

DEV = Path("artifacts/evaluations/astra/uk-mmo/62e68ecd5efe6a74")
DEST = DEV / "validation2024"
LOCK = DEST / "seal.json"
ISSUE = DEST / "issue.npz"


def seal():
    if LOCK.exists():
        raise FileExistsError(LOCK)
    DEST.mkdir(exist_ok=True)
    parent = DEV / "manifest.json"
    for f, sha in json.loads(parent.read_text())["files"].items():
        if digest(Path(f)) != sha:
            raise ValueError(f)
    a, ids = panel()
    m, p = forecast(a, 144, DEST)
    if m.sum() != 114:
        raise ValueError("Changed cohort")
    np.savez_compressed(
        ISSUE, ids=ids[m], past=a[0, m], seasonal=p["seasonal"], blend=p["blend"]
    )
    files = [
        Path(__file__),
        parent,
        DEV / "board.csv",
        DEV / "origins.csv",
        ISSUE,
        DEST / "joint.ubj",
        Path("docs/ASTRA_MMO_LOCK.md"),
        SOURCES,
        Path("scripts/astra_mmo_data.py"),
    ]
    with LOCK.open("x") as f:
        json.dump(
            dict(
                id="UK-MMO-03",
                date=datetime.now(UTC).isoformat(),
                model="blend",
                reference="seasonal",
                weights=[0.5, 0.5],
                files={str(k): digest(k) for k in files},
            ),
            f,
            indent=2,
        )
    print(digest(LOCK), digest(ISSUE))


def read_validation(path):
    cells = defaultdict(Decimal)
    months = set()
    with path.open(encoding="utf-8-sig", newline="") as f:
        header = next(csv.reader(f))
        if header[8] != "Species Code" or header[12] != "Value (£) (a)":
            raise ValueError("Schema")
        for line in f:
            if not line.startswith("2024,"):
                continue
            row = next(csv.reader([line], strict=True))
            m = int(row[1])
            amount = Decimal(row[12])
            if not row[8].strip() or not amount.is_finite() or not 1 <= m <= 12:
                raise ValueError("Invalid cell")
            cells[row[8].strip(), m] += amount
            months.add(m)
    if len(months) != 12:
        raise ValueError("Missing month")
    return cells


def score():
    for record in (LOCK, DEV / "manifest.json"):
        for f, sha in json.loads(record.read_text())["files"].items():
            if digest(Path(f)) != sha:
                raise ValueError(f)
    entry = json.loads(SOURCES.read_text())["files"][2]
    path = ROOT / entry["file"]
    if digest(path) != entry["sha256"]:
        raise ValueError("Changed source")
    with np.load(ISSUE) as z:
        d = dict(z)
    cells = read_validation(path)
    ids = d["ids"]
    y = np.array([[float(cells.get((i, m), 0)) for m in range(1, 13)] for i in ids])
    total = float(sum(cells.values()))
    out = {"source": entry["sha256"], "seal": digest(LOCK), "coverage": y.sum() / total}
    b = abs(d["seasonal"] - y)
    e = abs(d["blend"] - y)
    out["seasonal"] = metrics(y, d["seasonal"])
    candidate = metrics(y, d["blend"])
    out["blend"] = candidate
    out["gain"] = 100 * (1 - e.sum() / b.sum())
    for name, use in segments(d["past"][:, -12:], True).items():
        out[name] = (
            100 * (e[use].sum() / b[use].sum() - 1) if b[use].sum() > 0 else None
        )
    draws = np.random.default_rng(42).multinomial(
        len(y), np.full(len(y), 1 / len(y)), size=2000
    )
    delta = 100 * (draws @ (e - b).sum(1)) / (draws @ y.sum(1))
    out["ci"] = np.quantile(delta, [0.025, 0.975]).tolist()
    out["passed"] = bool(
        candidate["wape"] <= 30
        and abs(candidate["bias"]) <= 10
        and out["gain"] >= 5
        and candidate["rmse"] <= out["seasonal"]["rmse"]
        and out["high"] is not None
        and out["high"] <= 5
        and out["sparse"] is not None
        and out["sparse"] <= 10
    )
    output = DEST / "score.json"
    if output.exists():
        if json.loads(output.read_text()) != out:
            raise ValueError("Score mismatch")
    else:
        with output.open("x") as f:
            json.dump(out, f, indent=2)
    print(out)


if __name__ == "__main__":
    if sys.argv[1:] == ["seal"]:
        seal()
    elif sys.argv[1:] == ["score"]:
        score()
    else:
        raise ValueError("seal or score")
