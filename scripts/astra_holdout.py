"""Score only the sealed Iowa forecasts. No fitting or candidate search."""

import json
import sys
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from astra_compare import segments
from astra_iowa_data import RAW, digest
from astra_report import metrics


def score(out):
    lock = json.loads((out / "lock.json").read_text())
    for path, expected in lock["files"].items():
        if digest(Path(path)) != expected:
            raise ValueError(f"Changed after lock: {path}")
    with np.load(out / "locked.npz") as stream:
        d = dict(stream)
    source = RAW / "2017.zip"
    with ZipFile(source) as archive:
        frames = []
        for filename in archive.namelist():
            if filename.endswith(".csv"):
                with archive.open(filename) as f:
                    frames.append(
                        pd.read_csv(
                            f,
                            usecols=[
                                "invoice_id",
                                "ordered_on",
                                "item_no",
                                "sales_dollars",
                            ],
                            dtype={"invoice_id": str, "item_no": str},
                            encoding="latin1",
                        )
                    )
    df = pd.concat(frames, ignore_index=True)
    dates = pd.to_datetime(df.ordered_on, format="%Y-%m-%d")
    df["month"] = dates.dt.month
    if (
        len(df) != 2291276
        or not dates.dt.year.eq(2017).all()
        or df.month.nunique() != 12
        or df.invoice_id.duplicated().any()
        or df.item_no.isna().any()
    ):
        raise ValueError("Unexpected official 2017 coverage")
    grouped = df.groupby(["item_no", "month"]).sales_dollars
    totals = grouped.sum().where(grouped.count() == grouped.size())
    index = pd.MultiIndex.from_product([d["ids"], range(1, 13)])
    y = totals.reindex(index, fill_value=0).to_numpy().reshape(len(d["ids"]), 12)
    report = {
        "source": digest(source),
        "lock": digest(out / "lock.json"),
        "rows": len(df),
        "days": dates.groupby(df.month).nunique().tolist(),
        "missing": int(df.sales_dollars.isna().sum()),
        "negative": int((df.sales_dollars < 0).sum()),
        "absent": int((~index.isin(totals.index)).sum()),
        "share": np.nansum(y) / df.sales_dollars.sum(),
        "items": df.item_no.nunique(),
        "new_to_cohort": len(set(df.item_no) - set(d["ids"])),
    }
    masks = segments(d["past"][:, -12:], True)
    diff = d["past"][:, 12:] - d["past"][:, :-12]
    valid = (np.abs(diff).sum(1) > 0) & np.isfinite(y).all(1)
    for name in ["seasonal", "store50"]:
        p = d[name]
        err = (p - y)[valid]
        report[name] = {
            **metrics(y, p),
            "mase": (abs(err).mean(1) / abs(diff[valid]).mean(1)).mean(),
            "rmsse": np.sqrt((err**2).mean(1) / (diff[valid] ** 2).mean(1)).mean(),
            "scaled_n": int(valid.sum()),
            **{k: metrics(y[m], p[m]) for k, m in masks.items()},
            "horizons": [
                metrics(y[:, a:b], p[:, a:b]) for a, b in [(0, 3), (3, 6), (6, 12)]
            ],
        }
    n = len(y)
    w = np.random.default_rng(42).multinomial(n, np.ones(n) / n, size=2000).T
    delta = np.nansum(abs(y - d["store50"]) - abs(y - d["seasonal"]), 1)
    report["bootstrap"] = np.quantile(
        100 * (delta @ w) / (np.nansum(y, 1) @ w), [0.025, 0.975]
    ).tolist()
    np.save(out / "actual2017.npy", y)
    output = json.dumps(report, indent=2, allow_nan=False)
    (out / "holdout.json").write_text(output)
    print(output)


if __name__ == "__main__":
    score(Path(sys.argv[1]))
