"""Second reading with csv/Decimal, no project model or scoring functions."""

import csv
import hashlib
import json
from decimal import Decimal
from io import TextIOWrapper
from pathlib import Path
from zipfile import ZipFile

import numpy as np

DEST = Path("artifacts/evaluations/astra/iowa/catalog/lock17")
RAW = Path("data/raw/iowa/2021.zip")


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def audit():
    meta = json.loads((DEST / "audit.json").read_text())
    if meta["sha"] != sha(RAW):
        raise ValueError("Source changed")
    lock = json.loads((DEST / "lock.json").read_text())
    issue = DEST / "issue.npz"
    if lock["files"][issue.as_posix()] != sha(issue):
        raise ValueError("Issue changed")
    with np.load(issue) as z:
        ids = z["ids"]
        position = {str(k): i for i, k in enumerate(ids)}
        cents = np.zeros((len(ids) + 1, 12), dtype=np.int64)
        seen = set()
        with ZipFile(RAW) as archive:
            for name in archive.namelist():
                if not name.endswith(".csv"):
                    continue
                with TextIOWrapper(
                    archive.open(name), encoding="latin1", newline=""
                ) as stream:
                    reader = csv.reader(stream)
                    header = next(reader)
                    key, item, day, value = [
                        header.index(k)
                        for k in [
                            "invoice_id",
                            "item_no",
                            "ordered_on",
                            "sales_dollars",
                        ]
                    ]
                    for row in reader:
                        if row[key] in seen:
                            continue
                        seen.add(row[key])
                        year, month, _ = row[day].split("-")
                        if year != "2021" or not 1 <= int(month) <= 12:
                            raise ValueError(row[day])
                        v = Decimal(row[value]) * 100
                        if v != int(v):
                            raise ValueError("Non-cent amount")
                        cents[position.get(row[item], len(ids)), int(month) - 1] += int(
                            v
                        )
        if len(seen) != meta["rows"] or cents.sum() != round(meta["total"] * 100):
            raise ValueError("Source total mismatch")
        del seen
        y = cents[:-1] / 100
        with np.load(DEST / "actual.npz") as a:
            np.testing.assert_array_equal(a["ids"], ids)
            np.testing.assert_array_equal(a["actual"], y)
        with (DEST / "scores.csv").open() as f:
            for r in csv.DictReader(f):
                if r["group"] != "known":
                    continue
                diff = z[r["model"]] - y
                checks = [
                    100 * np.abs(diff).sum() / y.sum(),
                    100 * diff.sum() / y.sum(),
                    np.abs(diff).mean(),
                    np.linalg.norm(diff) / np.sqrt(diff.size),
                ]
                np.testing.assert_allclose(
                    checks,
                    [float(r[k]) for k in ["wape", "bias", "mae", "rmse"]],
                    rtol=1e-12,
                )
        print("Checked", y.size, "cells", cents.sum(), "cents")
        (DEST / "crosscheck.json").write_text(
            json.dumps(
                {
                    "script": sha(Path(__file__)),
                    "source": meta["sha"],
                    "cells": y.size,
                    "scores": sha(DEST / "scores.csv"),
                    "total_cents": int(cents.sum()),
                },
                indent=2,
            )
        )


if __name__ == "__main__":
    audit()
