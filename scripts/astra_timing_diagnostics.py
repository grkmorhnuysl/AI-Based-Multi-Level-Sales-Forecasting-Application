"""Post-issue timing diagnostics with separate ledger and score verification."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from astra_iowa_data import digest
from astra_timing import NAMES, YEARS


def reallocate(p, reference):
    denominator = p.sum(1, keepdims=True)
    multiplier = reference.sum(1, keepdims=True) / np.maximum(1e-15, denominator)
    return np.where(denominator > 0, p * multiplier, reference)


def verify(root):
    manifest = json.loads((root / "manifest.json").read_text())
    for path, sha in manifest["files"].items():
        if digest(Path(path)) != sha:
            raise ValueError(f"Changed source: {path}")
    catalog = root.parent.parent
    board = pd.read_csv(root / "board.csv")
    rows = []
    totals = []
    for year in YEARS:
        with np.load(root / f"{year}.npz") as f:
            d = dict(f)
        cash = pd.read_csv(catalog / f"{year}.csv", dtype={"item": str})
        actual = (
            cash.pivot(index="item", columns="month", values="cash")
            .reindex(d["ids"])
            .fillna(0)
        )
        np.testing.assert_array_equal(actual.to_numpy(), d["actual"])
        for group, mask in (
            ("added", ~d["core"]),
            ("recent", d["recent"]),
            ("known", np.ones(len(actual), bool)),
        ):
            y = d["actual"][mask]
            positive = y > 0
            for key in NAMES:
                p = d[key][mask]
                np.testing.assert_array_equal(d[key][d["core"]], d["life"][d["core"]])
                fixed = reallocate(p, d["life"][mask])
                np.testing.assert_allclose(fixed.sum(1), d["life"][mask].sum(1))
                row = {
                    "group": group,
                    "model": key,
                    "year": year,
                    "n": y.size,
                    "sales": y.sum(),
                    "ae": abs(p - y).sum(),
                    "se": ((p - y) ** 2).sum(),
                    "signed": (p - y).sum(),
                    "fixed_ae": abs(fixed - y).sum(),
                    "positive_ae": abs(p - y)[positive].sum(),
                    "zero_ae": p[~positive].sum(),
                    "positive_n": positive.sum(),
                    "missed_sales": y[p == 0].sum(),
                    "wape": 100 * abs(p - y).sum() / y.sum(),
                }
                if group != "known":
                    take = mask[~d["core"]]
                    for field in ["prob", "freq", "prior"]:
                        prediction = d[field] if field == "prior" else d[field][take]
                        row[field] = ((prediction - positive) ** 2).sum()
                rows.append(row)
    table = pd.DataFrame(rows)
    for (group, key), sub in table.groupby(["group", "model"]):
        s = sub.sum(numeric_only=True)
        anchor = board[(board.group == group) & (board.model == key)].iloc[0]
        np.testing.assert_allclose(
            [anchor.avg, anchor.bias, anchor.mae, anchor.rmse],
            [
                sub.wape.mean(),
                100 * s.signed / s.sales,
                s.ae / s.n,
                np.sqrt(s.se / s.n),
            ],
            atol=1e-8,
            rtol=0,
        )
        totals.append(
            {
                "group": group,
                "model": key,
                "wape": 100 * s.ae / s.sales,
                "fixed_wape": 100 * s.fixed_ae / s.sales,
                "positive_wape": 100 * s.positive_ae / s.sales,
                "zero_points": 100 * s.zero_ae / s.sales,
                "missed_pct": 100 * s.missed_sales / s.sales,
                "positive_pct": 100 * s.positive_n / s.n,
                **(
                    {f: s[f] / s.n for f in ["prob", "prior", "freq"]}
                    if group != "known"
                    else {}
                ),
            }
        )
    table.to_csv(root / "timing_origins.csv", index=False)
    results = pd.DataFrame(totals)
    results.to_csv(root / "timing_diagnostics.csv", index=False)
    print(results.round(4).to_string(index=False))


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
