"""IA-FWD-03. Separate issuing from scoring, fixed development-only weights."""

import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from astra_compare import segments
from astra_iowa import forecast, load
from astra_iowa_data import RAW, digest
from astra_oof import predict
from astra_report import metrics

COUNTS = {2017: 2291276, 2018: 2355558, 2019: 2380345, 2020: 2614365}


def read_year(year, ids, out):
    source = RAW / f"{year}.zip"
    path = out / f"ledger-{year}.npz"
    sha = digest(source)
    if path.exists():
        with np.load(path) as f:
            if str(f["sha"]) != sha or not np.array_equal(ids, f["ids"]):
                raise ValueError("Ledger mismatch")
            return f["panel"]
    with ZipFile(source) as z:
        parts = []
        for name in z.namelist():
            if name.endswith(".csv"):
                with z.open(name) as f:
                    parts.append(
                        pd.read_csv(
                            f,
                            encoding="latin1",
                            dtype={"item_no": str, "store_no": str, "invoice_id": str},
                            usecols=[
                                "ordered_on",
                                "invoice_id",
                                "item_no",
                                "store_no",
                                "sales_bottles",
                                "sales_dollars",
                            ],
                        )
                    )
    df = pd.concat(parts, ignore_index=True)
    dates = pd.to_datetime(df.ordered_on, format="%Y-%m-%d")
    if (
        len(df) != COUNTS[year]
        or df.isna().any().any()
        or df.invoice_id.duplicated().any()
        or not dates.dt.year.eq(year).all()
        or dates.dt.month.nunique() != 12
    ):
        raise ValueError("Ledger integrity failure")
    df["month"] = dates.dt.month
    grouped = df.groupby(["item_no", "month"]).agg(
        cash=("sales_dollars", "sum"),
        stores=("store_no", "nunique"),
        units=("sales_bottles", "sum"),
    )
    index = pd.MultiIndex.from_product([ids, range(1, 13)])
    panel = (
        grouped.reindex(index, fill_value=0).to_numpy(float).T.reshape(3, len(ids), 12)
    )
    tmp = path.with_suffix(".tmp.npz")
    np.savez_compressed(
        tmp,
        panel=panel,
        ids=ids,
        sha=sha,
        days=dates.groupby(df.month).nunique(),
        total=df.sales_dollars.sum(),
        absent=(~index.isin(grouped.index)).sum(),
        negative=(df.sales_dollars < 0).sum(),
        items=df.item_no.nunique(),
    )
    tmp.replace(path)
    return panel


def issue(root, out, year):
    panel, ids, hashes, _ = load()
    meta = json.loads((root / "manifest.json").read_text())
    if json.loads(json.dumps(hashes)) != meta["hashes"]:
        raise ValueError("Changed data")
    archive = []
    for start in meta["validation"]:
        with np.load(root / f"{start}.npz") as stream:
            if not np.array_equal(ids, stream["ids"]):
                raise ValueError("Changed IDs")
            archive.append(dict(stream))
    for old in range(2017, year):
        panel = np.concatenate([panel, read_year(old, ids, out)], axis=2)
    pred, timing = forecast(panel, panel.shape[2])
    current = {
        "seasonal": pred["seasonal"],
        "store50": pred["store50"],
        "past": panel[0],
    }
    models, _, _ = predict(archive, current)
    path = out / f"issue-{year}.npz"
    with path.open("xb") as file:
        np.savez_compressed(
            file,
            ids=ids,
            past=panel[0],
            seasonal=pred["seasonal"],
            local=models["local"],
        )
    files = [
        Path(__file__),
        Path("docs/ASTRA_FORWARD_PROTOCOL.md"),
        root / "manifest.json",
        *[
            Path("scripts") / f"astra_{name}.py"
            for name in ["iowa_data", "iowa", "compare", "oof", "report"]
        ],
        *[root / f"{s}.npz" for s in meta["validation"]],
        *[out / f"ledger-{s}.npz" for s in range(2017, year)],
        path,
    ]
    lock = {
        "id": "IA-FWD-03",
        "year": year,
        "date": datetime.now(UTC).isoformat(),
        "timing": timing["store50"],
        "files": {f.as_posix(): digest(f) for f in files},
    }
    target = out / f"lock-{year}.json"
    with target.open("x") as file:
        json.dump(lock, file, indent=2)
    print(year, digest(target), flush=True)


def run(root):
    out = root / "forward"
    out.mkdir(exist_ok=True)
    for year in range(2018, 2021):
        target = out / f"lock-{year}.json"
        if not target.exists():
            issue(root, out, year)
            return
        for path, sha in json.loads(target.read_text())["files"].items():
            if digest(Path(path)) != sha:
                raise ValueError("Lock broken")
    paths = []
    costs = []
    for year in range(2018, 2021):
        with np.load(out / f"issue-{year}.npz") as f:
            y = read_year(year, f["ids"], out)[0]
            masks = segments(f["past"][:, -12:], True)
            paths.append(np.stack([y, f["seasonal"], f["local"]]))
            for key in ["seasonal", "local"]:
                p = f[key]
                row = {"year": year, "model": key, **metrics(y, p)}
                for name, mask in masks.items():
                    row[name] = abs(p[mask] - y[mask]).sum()
                costs.append(row)
    table = pd.DataFrame(costs)
    table.to_csv(out / "summary.csv", index=False)
    print(table.to_string(index=False))
    y, a, b = np.stack(paths, axis=1)
    n = y.shape[1]
    weights = np.random.default_rng(42).multinomial(n, np.ones(n) / n, size=2000).T
    boot = (
        100 * (np.sum(abs(b - y) - abs(a - y), axis=2) @ weights) / (y.sum(2) @ weights)
    ).mean(0)
    print(metrics(y, a), metrics(y, b), np.quantile(boot, [0.025, 0.975]))
    print(table.groupby("model").sum(numeric_only=True)[["high", "sparse"]])


if __name__ == "__main__":
    run(Path(sys.argv[1]))
