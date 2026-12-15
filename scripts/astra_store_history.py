"""Build historical store recurrence without using future store or item lists."""

import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from astra_catalog_data import ROOT, load_catalog
from astra_iowa_data import RAW, digest

OUT = ROOT / "repeat"


def yearly(year, expected):
    if year not in range(2012, 2020):
        raise ValueError("Only closed history")
    path = OUT / f"{year}.npz"
    source = RAW / f"{year}.zip"
    if digest(source) != expected:
        raise ValueError("Changed source")
    if path.exists():
        with np.load(path) as f:
            if (
                str(f["code"]) == digest(Path(__file__))
                and str(f["source"]) == expected
            ):
                return pd.DataFrame(
                    {k: f[k] for k in ["item", "store", "month", "units"]}
                )
    frames = []
    with ZipFile(source) as z:
        for n in z.namelist():
            if n.endswith(".csv"):
                with z.open(n) as f:
                    df = pd.read_csv(
                        f,
                        usecols=["ordered_on", "item_no", "store_no", "sales_bottles"],
                        dtype={"item_no": str, "store_no": str},
                        encoding="latin1",
                    )
                    if (
                        df.isna().any().any()
                        or not df.ordered_on.str.startswith(str(year)).all()
                    ):
                        raise ValueError("Incomplete store data")
                    df["month"] = (
                        (year - 2012) * 12 + df.ordered_on.str[5:7].astype(int) - 1
                    )
                    frames.append(
                        df.groupby(["item_no", "store_no", "month"]).sales_bottles.sum()
                    )
    data = pd.concat(frames).groupby(level=[0, 1, 2]).sum().reset_index()
    data.columns = ["item", "store", "month", "units"]
    tmp = path.with_suffix(".tmp.npz")
    np.savez_compressed(
        tmp,
        code=digest(Path(__file__)),
        source=expected,
        item=data.item.to_numpy(str),
        store=data.store.to_numpy(str),
        month=data.month.to_numpy(),
        units=data.units.to_numpy(),
    )
    tmp.replace(path)
    return data


def summarize(df, cut):
    prev = df.loc[(df.month >= cut - 12) & (df.month < cut)].copy()
    prev["recent"] = prev.month >= cut - 3
    stores = prev.groupby(["item", "store"]).agg(
        count=("month", "nunique"),
        units=("units", "sum"),
        recent=("recent", "max"),
        first=("month", "min"),
    )
    stores["repeat"] = stores["count"] >= 2
    stores["returning"] = stores.recent & (stores["first"] < cut - 3)
    stores["single"] = stores.units.where(~stores["repeat"], 0)
    t = stores.groupby(level=0).agg(
        n=("count", "size"),
        months=("count", "mean"),
        repeat=("repeat", "mean"),
        recent=("recent", "sum"),
        returning=("returning", "sum"),
        units=("units", "sum"),
        largest=("units", "max"),
        single=("single", "sum"),
    )
    return pd.DataFrame(
        {
            "reach": np.log1p(t.n),
            "months": t.months,
            "repeat": t["repeat"],
            "retention": t.returning / t.recent.clip(lower=1),
            "concentration": t.largest / t.units.clip(lower=1),
            "single": t.single / t.units.clip(lower=1),
        }
    )


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    _, _, hashes = load_catalog()
    prev = None
    for year in range(2012, 2020):
        now = yearly(year, hashes[year])
        both = pd.concat([prev, now], ignore_index=True) if prev is not None else now
        for cut in range(12 * (year - 2012) + 3, 12 * (year - 2012) + 13, 3):
            if cut < 12:
                continue
            path = OUT / f"cut-{cut}.csv"
            summarize(both, cut).to_csv(path)
        prev = now
        print(year, flush=True)
    (OUT / "history.json").write_text(
        json.dumps(
            {
                "code": digest(Path(__file__)),
                "features": {p.name: digest(p) for p in OUT.glob("cut-*.csv")},
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    run()
