"""Retrospective diagnostics only. Never export oracle values to forecasting."""

import json
import numpy as np
import pandas as pd
from astra_catalog_report import bootstrap
from astra_volume import ROOT, YEARS, SOURCE, digest

DEST = ROOT / "volume" / "3ee3950bdfe8ddb5"


def profile_floor(y, p):
    # Minimize sum |y_i - a*p_i| over a>=0 using the weighted median.
    ratios = np.divide(y, p, out=np.zeros_like(y, dtype=float), where=p > 0)
    idx = np.argsort(ratios, axis=1)
    weights = np.take_along_axis(p, idx, axis=1)
    pos = (np.cumsum(weights, axis=1) >= weights.sum(1, keepdims=True) / 2).argmax(1)
    scale = np.take_along_axis(ratios, idx, axis=1)[np.arange(len(p)), pos]
    return abs(y - scale[:, None] * p).sum()


def run():
    frames = []
    rows = []
    board = pd.read_csv(DEST / "origins.csv")
    for year in YEARS:
        path = DEST / f"{year}.npz"
        if [digest(path), digest(path.with_suffix(".ubj"))] != json.loads(
            path.with_suffix(".json").read_text()
        ):
            raise ValueError("Broken checkpoint")
        with np.load(path) as z:
            d = dict(z)
        frames.append(d)
        y = d["actual"]
        with np.load(SOURCE / path.name) as z:
            np.testing.assert_array_equal(z["actual"], y)
            np.testing.assert_array_equal(z["ids"], d["ids"])
        for name in ["risk_mix", "repeat_tw", "annual", "price3"]:
            p = d[name]
            e = p - y
            scale = 100 / y.sum()
            row = board[
                (board.year == year) & (board.group == "known") & (board.model == name)
            ].iloc[0]
            np.testing.assert_allclose(
                [row.wape, row.bias, row.mae, row.rmse],
                [
                    scale * abs(e).sum(),
                    scale * e.sum(),
                    abs(e).mean(),
                    np.sqrt(np.mean(e**2)),
                ],
            )
            annual = p.sum(1)
            perfect = np.divide(
                y.sum(1), annual, out=np.zeros(len(y)), where=annual > 0
            )
            rows.append(
                dict(
                    year=year,
                    model=name,
                    level=scale * abs(e.sum(1)).sum(),
                    exact_positive_total=scale * abs(y - p * perfect[:, None]).sum(),
                    profile_floor=scale * profile_floor(y, p),
                )
            )
    table = pd.DataFrame(rows)
    table.to_csv(DEST / "diagnosis.csv", index=False)
    print(table.round(3).to_string(index=False))
    results = {}
    for ref, names in [("repeat_tw", ["annual", "price3"]), ("annual", ["price3"])]:
        ci = bootstrap(frames, "known", [ref, *names])
        for i, name in enumerate(names, 1):
            results[name + " minus " + ref] = ci[:, i].tolist()
    print(results)
    (DEST / "paired.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    run()
