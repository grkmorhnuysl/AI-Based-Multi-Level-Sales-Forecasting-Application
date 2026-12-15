"""Issue one fixed-origin Iowa forecast. No target-year observations are inputs."""

import json
import time
from datetime import UTC, datetime
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_catalog import life, load_catalog
from astra_catalog_data import MODELS, PARENT, ROOT
from astra_export import combine as core_prediction
from astra_interval import bounds
from astra_iowa import cohort, load
from astra_iowa_data import RAW, digest
from astra_recurrence_check import SOURCE, train
from astra_repeat import fit
from astra_risk import bands, combine, lookup
from astra_store_history import summarize, yearly
from astra_timing import forecast
from astra_timing_data import load_labels

DEST = ROOT / "lock17"
OLD = ROOT / "timing" / "c3b21ba778e05ed3"
WEIGHTS = OLD / "weights.json"
QUANTILES = SOURCE / "05165080b059d0d1" / "quantiles.json"
PROTOCOL = Path("docs/ASTRA_2021_PROTOCOL.md")


def extension(expected):
    source = RAW / "verified" / "2020.zip"
    if digest(source) != expected:
        raise ValueError("Source mismatch")
    fields = [
        "item_no",
        "ordered_on",
        "category_code",
        "vendor_number",
        "store_no",
        "sales_bottles",
    ]
    with ZipFile(source) as z, z.open("2020.csv") as f:
        d = pd.read_csv(
            f,
            encoding="latin1",
            usecols=fields,
            dtype={k: str for k in fields[:-1]},
            keep_default_na=False,
        )
    if len(d) != 2614365 or not d.ordered_on.str.startswith("2020-").all():
        raise ValueError("Unexpected 2020 archive")
    d["month"] = 95 + d.ordered_on.str[5:7].astype(int)
    keys = ["item_no", "month", "category_code", "vendor_number"]
    counts = d.groupby(keys).size().rename("n").reset_index()
    labels = counts.sort_values(
        [*keys[:2], "n", *keys[2:]], ascending=[True, True, False, True, True]
    ).drop_duplicates(keys[:2])
    stores = (
        d.groupby(["item_no", "store_no", "month"]).sales_bottles.sum().reset_index()
    )
    stores.columns = ["item", "store", "month", "units"]
    return labels, stores


def reference(h, ids, labels, store_lookup, year):
    core = cohort(h[0])
    with np.load(MODELS / "weights.npz") as f:
        np.testing.assert_array_equal(f["ids"], ids[core])
        weights = f["weight"]
    booster = xgb.Booster()
    booster.load_model(MODELS / f"{year}.ubj")
    booster.set_param({"nthread": 2})
    result = np.zeros((len(ids), 12))
    # Preserve the exact floating-point ledger on which the frozen trees were fit.
    base, base_ids, _, _ = load()
    np.testing.assert_array_equal(base_ids, ids[core])
    for closed in range(2017, year):
        with np.load(PARENT / "forward" / f"ledger-{closed}.npz") as f:
            np.testing.assert_array_equal(f["ids"], base_ids)
            base = np.concatenate([base, f["panel"]], axis=2)
    np.testing.assert_allclose(base, h[:3, core], rtol=0, atol=1e-8)
    result[core] = core_prediction(booster, base, weights)
    extra = h[:, ~core]
    keys = ids[~core]
    pred, aux = forecast(extra, keys, extra.shape[2], labels)
    mean, _ = fit(extra, keys, store_lookup)
    cube = np.stack([life(extra), pred["hurdle"], mean["mean"]], axis=2)
    mixing = np.array(json.loads(WEIGHTS.read_text())["risk_mix"]["weights"])
    result[~core] = combine(cube, bands(aux["prob"]), mixing)
    return result, core


def run():
    DEST.mkdir(exist_ok=True)
    if (DEST / "lock.json").exists():
        raise ValueError("Forecast already sealed")
    h, ids, hashes = load_catalog()
    labels = load_labels(hashes)
    if h.shape[-1] != 108 or not h[3].any(1).all():
        raise ValueError("Invalid past")
    t = time.perf_counter()
    known = h[3, :, :96].any(1)
    prior, _ = reference(h[:, known, :96], ids[known], labels, lookup, 2020)
    with np.load(OLD / "2020.npz") as d:
        np.testing.assert_array_equal(ids[known], d["ids"])
        np.testing.assert_allclose(prior, d["risk_mix"], rtol=1e-10, atol=1e-8)
    print("2020 reference reproduced", flush=True)
    current, stores = extension(hashes[2020])
    both = pd.concat([yearly(2019, hashes[2019]), stores], ignore_index=True)
    cuts = {end: summarize(both, end) for end in (99, 102, 105, 108)}
    del both, stores

    def extended(end):
        return cuts[end] if end > 96 else lookup(end)

    old, core = reference(
        h, ids, pd.concat([labels, current], ignore_index=True), extended, 2021
    )
    published = json.loads((MODELS / "2021.json").read_text())["products"]
    np.testing.assert_allclose(
        old[core], [published[i] for i in ids[core]], atol=0.005001, rtol=0
    )
    active, values = train(h, DEST / "regular.ubj")
    candidate = old.copy()
    candidate[active] = values
    past = h[0].copy()
    q = np.array(json.loads(QUANTILES.read_text())["grouped"])
    low, high = bounds(past[active], values, q)
    for p in [old, candidate, past[:, -12:], low, high]:
        if not np.isfinite(p).all() or (p < 0).any():
            raise ValueError("Invalid forecast")
    tmp = DEST / "issue.tmp.npz"
    np.savez_compressed(
        tmp,
        ids=ids,
        core=core,
        active=active,
        past=past,
        risk_mix=old,
        repeat_tw=candidate,
        seasonal=past[:, -12:],
        low=low,
        high=high,
    )
    tmp.replace(DEST / "issue.npz")
    print(len(ids), core.sum(), active.sum(), digest(DEST / "issue.npz"), flush=True)
    meta = {
        "id": "IA-LOCK-17",
        "date": datetime.now(UTC).isoformat(),
        "dataset": "Iowa USD",
        "sources": hashes,
        "train": "2012-01/2020-12",
        "test": "2021-01/2021-12",
        "candidate": "repeat_tw",
        "reference": "risk_mix",
        "calibration": "IA-RISK-07, IA-INTERVAL-16",
        "seed": 42,
        "seconds": time.perf_counter() - t,
        "versions": [np.__version__, pd.__version__, xgb.__version__],
    }
    files = [
        Path(__file__),
        PROTOCOL,
        *[PARENT / "forward" / f"ledger-{y}.npz" for y in range(2017, 2021)],
        DEST / "issue.npz",
        DEST / "regular.ubj",
        WEIGHTS,
        QUANTILES,
        OLD / "2020.npz",
        MODELS / "weights.npz",
        MODELS / "2021.json",
        *[MODELS / f"{y}.ubj" for y in (2020, 2021)],
        *[
            Path(f"scripts/astra_{mod}.py")
            for mod in (
                "catalog",
                "catalog_data",
                "iowa",
                "iowa_data",
                "export",
                "share",
                "recurrence",
                "recurrence_check",
                "risk",
                "timing",
                "timing_data",
                "store_history",
                "repeat",
                "interval",
            )
        ],
    ]
    meta["files"] = {p.as_posix(): digest(p) for p in files}
    with (DEST / "lock.json").open("x") as f:
        json.dump(meta, f, indent=2)


if __name__ == "__main__":
    run()
