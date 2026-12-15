"""Verify frozen OOF weights, independent pooled scores and historical labels."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from astra_iowa_data import digest
from astra_risk import CAL, YEARS


def check(root, gbp):
    for folder in [root, gbp]:
        files = json.loads((folder / "manifest.json").read_text())["files"]
        if any(digest(Path(path)) != sha for path, sha in files.items()):
            raise ValueError("Changed run inputs")
    files = json.loads((root / "manifest.json").read_text())["files"]
    weights = json.loads((root / "weights.json").read_text())
    frames = []
    for year in CAL:
        with np.load(root / f"cal-{year}.npz") as f:
            frames.append((f["y"], f["x"], f["g"]))
    y, x, g = [np.concatenate(items) for items in zip(*frames, strict=True)]
    base = x[:, :, 0] - y
    for key, record in weights.items():
        w = np.array(record["weights"])
        np.testing.assert_allclose(w.sum(1), 1)
        assert w.min() >= 0
        error = np.einsum("ijk,ijk->ij", x, w[g % len(w)]) - y
        if key != "free_mix":
            assert abs(error.sum()) <= abs(base.sum()) + 1e-5 * y.sum()
            assert (error**2).sum() <= (base**2).sum() * (1 + 1e-7)
        print(
            key,
            "calibration",
            abs(error).sum() / abs(base).sum(),
            np.linalg.norm(error) / np.linalg.norm(base),
        )
    table = pd.read_csv(root / "board.csv")
    for key, record in weights.items():
        w = np.array(record["weights"])
        ys = []
        ps = []
        for year in YEARS:
            with (
                np.load(root / f"{year}.npz") as f,
                np.load(
                    next(
                        Path(k)
                        for k in files
                        if "/repeat/" in k and k.endswith(f"/{year}.npz")
                    )
                ) as prev,
            ):
                m = ~f["core"]
                labels = (f["prob"] >= 0.5).astype(int) + (f["prob"] >= 0.9).astype(int)
                for j in range(3):
                    group = labels == j
                    direct = sum(
                        (prev if name == "mean" else f)[name][m][group] * v
                        for name, v in zip(
                            ["life", "hurdle", "mean"], w[j % len(w)], strict=True
                        )
                    )
                    np.testing.assert_allclose(direct, f[key][m][group])
                np.testing.assert_array_equal(f[key][~m], f["life"][~m])
                ys.append(f["actual"][m])
                ps.append(f[key][m])
        err = np.concatenate(ps) - np.concatenate(ys)
        row = table[(table.group == "added") & (table.model == key)].iloc[0]
        np.testing.assert_allclose(
            [row.mae, row.rmse, row.bias],
            [
                abs(err).mean(),
                np.linalg.norm(err) / np.sqrt(err.size),
                100 * err.sum() / np.concatenate(ys).sum(),
            ],
        )
    ledger = pd.read_csv(
        "data/canonical/online_retail_II.csv",
        usecols=["sale_date", "product_id", "customer_id", "revenue"],
        dtype={"product_id": str, "customer_id": str},
    )
    ledger["period"] = pd.to_datetime(ledger.sale_date).dt.to_period("M")
    ledger["value"] = np.rint(ledger.revenue * 10000).astype("int64")
    board = pd.read_csv(gbp / "board.csv")
    for scope in ["product", "customer"]:
        matrix = (
            ledger.groupby([scope + "_id", "period"]).value.sum().unstack(fill_value=0)
        )
        history = matrix.loc[:, "2009-12":"2010-11"]
        mask = history.iloc[:, 0].gt(0) & history.gt(0).sum(axis=1).ge(6)
        y = matrix.loc[mask, "2010-12":"2011-11"].to_numpy() / 10000
        with np.load(gbp / f"{scope}.npz") as f:
            np.testing.assert_array_equal(y, f["actual"])
            for row in board[board.scope == scope].itertuples():
                pred = f[row.model]
                np.testing.assert_allclose(pred.sum(0), f["calendar"].sum(0))
                err = pred - y
                np.testing.assert_allclose(
                    [row.wape, row.mae, row.rmse, row.bias],
                    [
                        100 * abs(err).sum() / y.sum(),
                        abs(err).mean(),
                        np.linalg.norm(err) / np.sqrt(y.size),
                        100 * err.sum() / y.sum(),
                    ],
                )
        print(scope, y.shape, "verified")


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]))
