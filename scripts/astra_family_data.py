"""Monthly point-in-time labels for catalog family. No target-year joins."""

import json
from pathlib import Path
from zipfile import ZipFile

import pandas as pd
from astra_catalog_data import ROOT, load_catalog
from astra_iowa_data import RAW, digest

OUT = ROOT / "family"
FIELDS = ["item_no", "ordered_on", "im_desc", "bottle_volume_ml", "pack"]


def build(year, expected):
    if year not in range(2012, 2020):
        raise ValueError("Outside history")
    source = RAW / f"{year}.zip"
    if digest(source) != expected:
        raise ValueError("Source changed")
    target = OUT / f"{year}.csv"
    meta = target.with_suffix(".json")
    code = digest(Path(__file__))
    if target.exists() and meta.exists():
        record = json.loads(meta.read_text())
        if record == {"source": expected, "output": digest(target), "code": code}:
            return
    pieces = []
    with ZipFile(source) as z:
        for key in z.namelist():
            if not key.endswith(".csv"):
                continue
            with z.open(key) as f:
                for d in pd.read_csv(
                    f,
                    encoding="latin1",
                    usecols=FIELDS,
                    dtype=str,
                    keep_default_na=False,
                    chunksize=300000,
                ):
                    if not d.ordered_on.str.startswith(str(year)).all():
                        raise ValueError("Wrong archive year")
                    d["month"] = (
                        (year - 2012) * 12 + d.ordered_on.str[5:7].astype(int) - 1
                    )
                    pieces.append(
                        d.groupby(
                            ["item_no", "month", "im_desc", "bottle_volume_ml", "pack"]
                        ).size()
                    )
    counts = (
        pd.concat(pieces).groupby(level=[0, 1, 2, 3, 4]).sum().rename("n").reset_index()
    )
    modal = counts.sort_values(
        ["item_no", "month", "n", "im_desc", "bottle_volume_ml", "pack"],
        ascending=[True, True, False, True, True, True],
    ).drop_duplicates(["item_no", "month"])
    modal.to_csv(target, index=False)
    meta.write_text(
        json.dumps({"source": expected, "output": digest(target), "code": code})
    )
    print(year, len(modal), flush=True)


def load_labels(hashes):
    parts = []
    for year in range(2012, 2020):
        path = OUT / f"{year}.csv"
        if json.loads(path.with_suffix(".json").read_text()) != {
            "source": hashes[year],
            "output": digest(path),
            "code": digest(Path(__file__)),
        }:
            raise ValueError("Rebuild family labels")
        parts.append(
            pd.read_csv(
                path,
                dtype={k: str for k in FIELDS if k != "ordered_on"},
                keep_default_na=False,
            )
        )
    return pd.concat(parts, ignore_index=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    _, _, hashes = load_catalog()
    for year in range(2012, 2020):
        build(year, hashes[year])
