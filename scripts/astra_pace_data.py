"""Cache daily activity only for closed Iowa history."""

from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from astra_catalog_data import ROOT, load_catalog
from astra_iowa_data import RAW, digest

OUT = ROOT / "pace"
BASE = pd.Timestamp("2012-01-01")


def cache(year, expected):
    if year not in range(2012, 2020):
        raise ValueError("Closed years only")
    source = RAW / f"{year}.zip"
    if digest(source) != expected:
        raise ValueError("Source mismatch")
    key = digest(Path(__file__))
    dest = OUT / f"{year}-{key[:10]}.npz"
    if dest.exists() and digest(dest) == dest.with_suffix(".sha256").read_text():
        with np.load(dest) as z:
            if str(z["source"]) == expected and str(z["code"]) == key:
                return dest
    parts = []
    with ZipFile(source) as z:
        for k in z.namelist():
            if not k.endswith(".csv"):
                continue
            with z.open(k) as f:
                for frame in pd.read_csv(
                    f,
                    encoding="latin1",
                    usecols=["ordered_on", "item_no", "sales_bottles"],
                    dtype={"item_no": str},
                    chunksize=300000,
                ):
                    if (
                        frame.isna().any().any()
                        or not frame.ordered_on.str.startswith(str(year)).all()
                    ):
                        raise ValueError(year)
                    parts.append(
                        frame.groupby(["item_no", "ordered_on"]).sales_bottles.agg(
                            ["sum", "size"]
                        )
                    )
    daily = pd.concat(parts).groupby(level=[0, 1]).sum().reset_index()
    tmp = dest.with_suffix(".tmp.npz")
    np.savez_compressed(
        tmp,
        source=expected,
        code=key,
        item=daily.item_no.to_numpy(str),
        day=(pd.to_datetime(daily.ordered_on) - BASE).dt.days.to_numpy(),
        units=daily["sum"].to_numpy(),
        rows=daily["size"].to_numpy(),
    )
    tmp.replace(dest)
    dest.with_suffix(".sha256").write_text(digest(dest))
    return dest


def prepare(hashes):
    OUT.mkdir(exist_ok=True)
    paths = []
    for year in range(2012, 2020):
        paths.append(cache(year, hashes[year]))
        print(year, flush=True)
    return paths


if __name__ == "__main__":
    prepare(load_catalog()[2])
