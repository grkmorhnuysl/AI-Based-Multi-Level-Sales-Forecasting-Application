"""Offline only. Effective prices are unknown at issue and never used in training."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from astra_quantity import ROOT, load_catalog, digest
from astra_catalog_report import bootstrap

DEST = ROOT / "quantity" / "003389d22ad42764"


def audit(folder=DEST):
    config = json.loads((folder / "manifest.json").read_text())
    for f, sha in config["files"].items():
        if digest(Path(f)) != sha:
            raise ValueError(f)
    panel, ids, hashes = load_catalog()
    if config["source"] != {str(k): v for k, v in hashes.items()}:
        raise ValueError("Changed data")
    rows = []
    jan = []
    for c in config["validation"]:
        name = str(c if c % 12 else 2012 + c // 12)
        path = folder / f"{name}.npz"
        if [digest(path), digest(path.with_suffix(".ubj"))] != json.loads(
            path.with_suffix(".json").read_text()
        ):
            raise ValueError(path)
        with np.load(path) as z:
            d = dict(z)
        known = panel[3, :, :c].any(1)
        np.testing.assert_array_equal(ids[known], d["ids"])
        u = d["use"]
        y = panel[0, known, c : c + 12]
        np.testing.assert_allclose(y, d["actual"], atol=1e-6)
        np.testing.assert_allclose(d["quantity"].sum(1), d["price3"].sum(1))
        np.testing.assert_allclose(d["direct"][u], d["qty"] * d["unit_price"][:, None])
        for k in ("direct", "quantity"):
            np.testing.assert_array_equal(d[k][~u], d["price3"][~u])
        if c % 12 == 0:
            jan.append(d)
        units = panel[2, known, c : c + 12][u]
        realized = np.divide(
            y[u],
            units,
            out=np.broadcast_to(d["unit_price"][:, None], units.shape).copy(),
            where=units > 0,
        )
        scenario = d["direct"].copy()
        scenario[u] = realized * d["qty"]
        for k in ("repeat_tw", "price3", "direct", "quantity", "retrospective_price"):
            p = scenario if k == "retrospective_price" else d[k]
            e = p - y
            rows.append(
                dict(
                    month=c,
                    offset=bool(c % 12),
                    model=k,
                    n=y.size,
                    ae=abs(e).sum(),
                    se=np.square(e).sum(),
                    net=e.sum(),
                    sales=y.sum(),
                    wape=100 * abs(e).sum() / y.sum(),
                )
            )
    df = pd.DataFrame(rows)
    df.to_csv(folder / "checks.csv", index=False)
    print(df.pivot(index="month", columns="model", values="wape").round(3))
    for off, g in df.groupby("offset"):
        v = g.groupby("model").sum(numeric_only=True)
        w = g.pivot(index="month", columns="model", values="wape")
        print(
            "Extra starts",
            off,
            pd.DataFrame(
                dict(
                    avg=w.mean(),
                    mae=v.ae / v.n,
                    rmse=np.sqrt(v.se / v.n),
                    bias=100 * v.net / v.sales,
                    vs_price=w.lt(w.price3, axis=0).sum(),
                    vs_repeat=w.lt(w.repeat_tw, axis=0).sum(),
                )
            )
            .round(4)
            .to_string(),
        )
    print("quantity - repeat", bootstrap(jan, "known", ["repeat_tw", "quantity"])[:, 1])


if __name__ == "__main__":
    audit()
