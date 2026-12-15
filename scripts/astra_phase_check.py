"""Audit phase snapshots, paired errors and predeclared stability requirements."""

import json
from pathlib import Path
import numpy as np
import pandas as pd
from astra_phase import ROOT, digest, load_catalog
from astra_catalog_report import bootstrap

DEST = ROOT / "phase" / "6311165d782328ce"


def run(folder=DEST):
    meta = json.loads((folder / "manifest.json").read_text())
    for f, sha in meta["files"].items():
        if digest(Path(f)) != sha:
            raise ValueError(f)
    panel, ids, hashes = load_catalog()
    if meta["source"] != {str(k): v for k, v in hashes.items()}:
        raise ValueError("Changed ledger")
    rows = []
    jan = []
    for c in meta["validation"]:
        key = str(c if c % 12 else 2012 + c // 12)
        path = folder / f"{key}.npz"
        if digest(path) != path.with_suffix(".sha256").read_text():
            raise ValueError(path)
        with np.load(path) as z:
            d = dict(z)
        known = panel[3, :, :c].any(1)
        np.testing.assert_array_equal(d["ids"], ids[known])
        y = panel[0, known, c : c + 12]
        np.testing.assert_allclose(y, d["actual"], atol=1e-6)
        np.testing.assert_allclose(
            d["phase"], (d["quantity"] + d["feb"] + d["mar"]) / 3
        )
        np.testing.assert_allclose(d["phase"].sum(1), d["price3"].sum(1))
        np.testing.assert_array_equal(d["phase"][~d["use"]], d["price3"][~d["use"]])
        if c % 12 == 0:
            jan.append(d)
        # Exploratory attribution only. Ranks are fixed at each issue date.
        prior = np.nansum(panel[0, known, c - 12 : c], axis=1)
        top = np.argsort(-prior, kind="stable")[: int(np.ceil(0.01 * len(y)))]
        for k in meta["models"]:
            if k == "risk_mix" and c % 12:
                continue
            e = d[k] - y
            rows.append(
                dict(
                    cut=c,
                    offset=bool(c % 12),
                    model=k,
                    ae=abs(e).sum(),
                    se=(e**2).sum(),
                    top1_se=(e[top] ** 2).sum(),
                    top1_ae=abs(e[top]).sum(),
                    net=e.sum(),
                    n=y.size,
                    sales=y.sum(),
                    wape=100 * abs(e).sum() / y.sum(),
                )
            )
    df = pd.DataFrame(rows)
    df.to_csv(folder / "checks.csv", index=False)
    print(df.pivot(index="cut", columns="model", values="wape").round(4).to_string())
    decision = {}
    for off, g in df.groupby("offset"):
        v = g.groupby("model").sum(numeric_only=True)
        w = g.pivot(index="cut", columns="model", values="wape")
        stats = pd.DataFrame(
            dict(
                avg=w.mean(),
                mae=v.ae / v.n,
                rmse=np.sqrt(v.se / v.n),
                bias=100 * v.net / v.sales,
                phase_wins=w.gt(w.phase, axis=0).sum(),
            )
        )
        print(off, stats.round(4).to_string())
        decision["offset" if off else "january"] = stats.to_dict()
        if off:
            decision["offset_pass"] = all(
                stats.phase_wins[k] >= 8 and stats.rmse.phase <= stats.rmse[k]
                for k in ("repeat_tw", "price3")
            )
        else:
            ci = {
                k: bootstrap(jan, "known", [k, "phase"])[:, 1].tolist()
                for k in ("price3", "quantity", "repeat_tw")
            }
            print(ci)
            decision["paired"] = ci
            decision["january_pass"] = bool(
                stats.phase_wins.price3 == 3
                and ci["price3"][1] < 0
                and stats.rmse.phase <= min(stats.rmse.price3, stats.rmse.quantity)
                and stats.avg.phase <= stats.avg.quantity
                and abs(stats.bias.phase) <= abs(stats.bias.price3) + 1e-10
            )
            decision["strong_numeric"] = bool(
                w.phase.max() <= 30
                and abs(stats.bias.phase) <= 10
                and stats.mae.phase <= 0.95 * stats.mae.risk_mix
                and stats.rmse.phase <= stats.rmse.risk_mix
            )
    (folder / "decision.json").write_text(json.dumps(decision, indent=2))


if __name__ == "__main__":
    run()
