"""Verified Iowa ledger, retaining all item codes through 2020."""

import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from astra_forward import COUNTS
from astra_iowa_data import OUT, RAW, digest

PARENT = OUT / "fd75c880df1b6004"
ROOT = OUT / "catalog"
MODELS = Path("artifacts/models/astra-iowa")


def aggregate(year):
    if year not in COUNTS:
        raise ValueError("Year outside study")
    path = ROOT / f"{year}.csv"
    meta = path.with_suffix(".json")
    source = (RAW / "verified" if year == 2020 else RAW) / f"{year}.zip"
    sha = digest(source)
    with np.load(PARENT / "forward" / f"ledger-{year}.npz") as f:
        if sha != str(f["sha"]):
            raise ValueError("Unexpected source")
        total = float(f["total"])
    if meta.exists() and path.exists():
        rec = json.loads(meta.read_text())
        if (
            rec["sha"] == sha
            and rec["output"] == digest(path)
            and rec["code"] == digest(Path(__file__))
        ):
            return
    fields = ["ordered_on", "item_no", "store_no", "sales_bottles", "sales_dollars"]
    with ZipFile(source) as z:
        frames = []
        for key in z.namelist():
            if key.endswith(".csv"):
                with z.open(key) as stream:
                    frames.append(
                        pd.read_csv(
                            stream,
                            encoding="latin1",
                            usecols=fields,
                            dtype={"item_no": str, "store_no": str},
                        )
                    )
    df = pd.concat(frames, ignore_index=True)
    del frames
    df["month"] = df.ordered_on.str[:7]
    if len(df) != COUNTS[year] or df.isna().any().any() or df.month.nunique() != 12:
        raise ValueError("Incomplete ledger")
    df["cents"] = np.rint(df.sales_dollars * 100).astype("int64")
    if abs(df.cents.sum() / 100 - total) > 0.01:
        raise ValueError("Control total mismatch")
    stores = df.groupby("store_no").month.nunique()
    always = df.store_no.isin(stores.index[stores == 12])
    df["continuous"] = df.cents.where(always, 0)
    tab = (
        df.groupby(["item_no", "month"])
        .agg(
            cash=("cents", "sum"),
            units=("sales_bottles", "sum"),
            stores=("store_no", "nunique"),
            rows=("cents", "size"),
            continuous=("continuous", "sum"),
        )
        .reset_index()
    )
    tab[["cash", "continuous"]] = tab[["cash", "continuous"]] / 100
    tab.rename(columns={"item_no": "item"}).to_csv(path, index=False)
    meta.write_text(
        json.dumps(
            {
                "year": year,
                "sha": sha,
                "output": digest(path),
                "code": digest(Path(__file__)),
                "stores": len(stores),
                "continuous": int((stores == 12).sum()),
                "share": df.continuous.sum() / df.cents.sum(),
            },
            indent=2,
        )
    )
    print(year, flush=True)


def load_catalog():
    parts = []
    hashes = {}
    for year in range(2012, 2021):
        path = (OUT if year <= 2016 else ROOT) / f"{year}.csv"
        meta = json.loads(path.with_suffix(".json").read_text())
        if digest(path) != meta.get("output_sha256", meta.get("output")):
            raise ValueError("Changed aggregate")
        hashes[year] = meta.get("source_sha256", meta.get("sha"))
        parts.append(pd.read_csv(path, dtype={"item": str}))
    table = pd.concat(parts).set_index(["item", "month"]).unstack(fill_value=0)
    if list(table.cash.columns) != list(
        pd.period_range("2012-01", "2020-12", freq="M").astype(str)
    ):
        raise ValueError("Incomplete ledger calendar")
    panel = np.stack(
        [table[k].to_numpy(float) for k in ("cash", "stores", "units", "rows")]
    )
    return panel, table.index.to_numpy(str), hashes


if __name__ == "__main__":
    ROOT.mkdir(exist_ok=True, parents=True)
    for year in range(2017, 2021):
        aggregate(year)
