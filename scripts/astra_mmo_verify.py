"""Independent cross-check of the already scored MMO validation. Never loads test amounts."""

import io
import json

import numpy as np
import pandas as pd
from astra_mmo_lock import DEST, ISSUE, ROOT, SOURCES, digest


def run():
    score = json.loads((DEST / "score.json").read_text())
    path = ROOT / json.loads(SOURCES.read_text())["files"][2]["file"]
    if (
        digest(path) != score["source"]
        or digest(ISSUE)
        != json.loads((DEST / "seal.json").read_text())["files"][str(ISSUE)]
    ):
        raise ValueError("Validation inputs changed")
    with path.open(encoding="utf-8-sig") as f:
        lines = io.StringIO("".join(line for line in f if line.startswith("2024,")))
    data = pd.read_csv(lines, header=None, usecols=[1, 8, 12], keep_default_na=False)
    with np.load(ISSUE) as z:
        a = (
            data.groupby([8, 1])[12]
            .sum()
            .unstack()
            .reindex(index=z["ids"], columns=range(1, 13))
        )
        y = a.fillna(0).values
        sparse = (z["past"][:, -12:] > 0).sum(1) <= 6
        print("Absent cells", a.isna().sum().sum(), "Sparse species", sparse.sum())
        for key in ["seasonal", "blend"]:
            e = abs(y - z[key])
            np.testing.assert_allclose(
                [e.sum() / y.sum() * 100, e.mean(), (e**2).mean() ** 0.5],
                [score[key][m] for m in ["wape", "mae", "rmse"]],
            )
            print(
                key,
                "sparse MAE",
                e[sparse].mean(),
                "WAPE by horizon",
                [
                    float(e[:, p:q].sum() / y[:, p:q].sum() * 100)
                    for p, q in [(0, 3), (3, 6), (6, 12)]
                ],
            )


if __name__ == "__main__":
    run()
