"""Post-score analysis. Actual store counts are never fed to training."""

import json
from pathlib import Path
import numpy as np
import pandas as pd
from astra_reach import ROOT, YEARS, digest, load_catalog

DEST = ROOT / "reach" / "e84f179f93ae0ae6"


def run():
    panel, ids, hashes = load_catalog()
    meta = json.loads((DEST / "manifest.json").read_text())
    if meta["source"] != {str(k): v for k, v in hashes.items()}:
        raise ValueError("Input changed")
    scores = pd.read_csv(DEST / "origins.csv")
    rows = []
    for year in YEARS:
        for f, sha in json.loads((DEST / str(year) / "done.json").read_text()).items():
            if digest(Path(f)) != sha:
                raise ValueError(f)
        cut = (year - 2012) * 12
        selected = ~panel[3, :, : cut - 12].any(1) & panel[3, :, cut - 12 : cut].any(1)
        y, n = panel[:2, selected, cut : cut + 12]
        with np.load(DEST / f"{year}.npz") as z:
            m = z["recent"]
            np.testing.assert_array_equal(ids[selected], z["ids"][m])
            np.testing.assert_allclose(y, z["actual"][m])
            np.testing.assert_allclose(z["reach"][m], z["count_pred"] * z["unit_pred"])
            pred = {key: z[key][m] for key in [*meta["models"], "plain"]}
            for key in meta["models"]:
                np.testing.assert_array_equal(z[key][~m], z["risk_mix"][~m])
            pred["oracle_stores"] = n * z["unit_pred"]
            total = z["actual"].sum()
            fixed = abs(z["actual"][~m] - z["risk_mix"][~m]).sum()
            pred["oracle_inactive"] = np.where(
                y.sum(1, keepdims=True) > 0, pred["risk_mix"], 0
            )
            for key, p in pred.items():
                err = p - y
                ae = abs(err).sum(1)
                wape = 100 * ae.sum() / y.sum()
                bias = 100 * err.sum() / y.sum()
                mae = ae.sum() / y.size
                rmse = np.sqrt(np.mean(err**2))
                if key in meta["models"]:
                    record = scores[
                        (scores.year == year)
                        & (scores.group == "recent")
                        & (scores.model == key)
                    ].iloc[0]
                    np.testing.assert_allclose(
                        [record.wape, record.bias, record.mae, record.rmse],
                        [wape, bias, mae, rmse],
                    )
                rows.append(
                    dict(
                        year=year,
                        model=key,
                        catalog_wape=100 * (fixed + ae.sum()) / total,
                        catalog_floor_if_only_recent_changes=100 * fixed / total,
                        wape=wape,
                        bias=bias,
                        mae=mae,
                        rmse=rmse,
                        ae=ae.sum(),
                        sales=y.sum(),
                        zero_ae=ae[y.sum(1) == 0].sum(),
                        top10=100 * np.sort(ae)[-10:].sum() / ae.sum(),
                    )
                )
    df = pd.DataFrame(rows)
    df.to_csv(DEST / "diagnostics.csv", index=False)
    print(df.pivot(index="model", columns="year", values="wape").round(3))
    totals = df.groupby("model").sum(numeric_only=True)
    print((100 * totals.zero_ae / totals.ae).round(3))
    board = pd.read_csv(DEST / "board.csv")
    print(
        board[board.group.isin(["known", "recent"])][
            ["group", "model", "avg", "bias", "mae", "rmse", "gain", "low", "high_ci"]
        ]
        .round(3)
        .to_string(index=False)
    )


if __name__ == "__main__":
    run()
