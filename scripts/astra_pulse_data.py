"""Monthly stores with large purchases. Only current and earlier months enter flags."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from astra_store_history import OUT, digest, load_catalog
from astra_catalog_data import ROOT

BASE = ROOT / "pulse"
RADIX = 2**32


def ledger(ids, hashes, panel, end):
    if end > 96:
        raise ValueError("Only through 2019")
    for year in range(2012, 2012 + (end + 11) // 12):
        with np.load(OUT / f"{year}.npz") as z:
            if str(z["source"]) != hashes[year] or str(z["code"]) != digest(
                Path("scripts/astra_store_history.py")
            ):
                raise ValueError("Cache changed")
            item, store, month, qty = (
                z[k] for k in ("item", "store", "month", "units")
            )
        index = np.searchsorted(ids, item)
        np.testing.assert_array_equal(ids[index], item)
        if store.dtype.itemsize > 16 or np.any(qty < 0):
            raise ValueError("Store or units invalid")
        token = np.char.encode(store, "ascii").astype("S4").view("<u4")
        keys = index.astype(np.int64) * RADIX + token.astype(np.int64)
        start = 12 * (year - 2012)
        for t in range(start, min(end, start + 12)):
            take = (month == t) & (qty > 0)
            key = keys[take]
            sort = np.argsort(key)
            k = key[sort]
            u = qty[take][sort]
            if not len(k) or (np.diff(k) <= 0).any():
                raise ValueError("Incomplete or duplicate store month")
            np.testing.assert_array_equal(
                np.bincount(k // RADIX, weights=u, minlength=len(ids)), panel[2, :, t]
            )
            yield k, u


def values(month, keys):
    k, v = month
    loc = np.searchsorted(k, keys).clip(max=len(k) - 1)
    return np.where(k[loc] == keys, v[loc], 0)


def status(history, current):
    keys, units = current
    if len(history) != 12:
        raise ValueError("Exactly twelve preceding months")
    count = np.zeros(len(keys), dtype=int)
    total = np.zeros(len(keys))
    for month in history:
        q = values(month, keys)
        total += q
        count += q > 0
    typical = total / np.maximum(1, count)
    eligible = count >= 4
    large = eligible & (units >= 2 * typical)
    return count, total, typical, eligible, large


def signals(months, n):
    history = []
    for keys, units in months:
        if len(history) == 12:
            _, _, typical, eligible, large = status(history, (keys, units))
            item = keys // RADIX

            def sums(v):
                return np.bincount(item, weights=v, minlength=n)

            total = np.maximum(1, sums(units))
            yield np.stack(
                [
                    sums(large * units) / total,
                    sums(large * (units - typical)) / total,
                    sums(eligible * units) / total,
                    sums(large) / np.maximum(1, sums(eligible)),
                ],
                1,
            )
            history.pop(0)
        history.append((keys, units))


def diagnostic(months):
    rows = []
    for t in range(24, len(months) - 3):
        keys, u = months[t]
        count, total, typical, ok, large = status(months[t - 12 : t], months[t])
        normal = ok & (u >= 0.75 * typical) & (u <= 1.25 * typical)
        group = (keys // RADIX) * 13 + count
        size = group.max() + 1

        def sums(mask, v):
            return np.bincount(group[mask], weights=v[mask], minlength=size)

        a = sums(large, np.ones(len(u)))
        b = sums(normal, np.ones(len(u)))
        both = (a > 0) & (b > 0)
        next3 = np.stack([values(m, keys) for m in months[t + 1 : t + 4]])
        row = dict(t=t, events=int(a.sum()), matched=int(a[both].sum()))
        for label, v in [
            ("again", next3[0] > 0),
            ("one", 12 * next3[0] / np.maximum(1, total)),
            ("three", 4 * next3.sum(0) / np.maximum(1, total)),
        ]:
            row[label + "_large"] = sums(large, v)[both].sum()
            row[label + "_normal"] = (sums(normal, v)[both] * a[both] / b[both]).sum()
        rows.append(row)
    return pd.DataFrame(rows)


def run():
    BASE.mkdir(exist_ok=True)
    panel, ids, hashes = load_catalog()
    df = diagnostic(list(ledger(ids, hashes, panel, 72)))
    df.to_csv(BASE / "matched.csv", index=False)
    print(
        df[["events", "matched"]].sum(),
        df.iloc[:, 3:].sum() / df.matched.sum(),
        flush=True,
    )
    data = np.stack(
        list(signals(ledger(ids, hashes, panel, 96), len(ids))), axis=1
    ).astype("float32")
    target = BASE / "signals.npz"
    np.savez_compressed(target, ids=ids, data=data)
    files = [
        Path(__file__),
        Path("docs/ASTRA_PULSE_PROTOCOL.md"),
        target,
        BASE / "matched.csv",
        *[OUT / f"{year}.npz" for year in range(2012, 2020)],
    ]
    (BASE / "signals.json").write_text(
        json.dumps({str(p): digest(p) for p in files}, indent=2)
    )


if __name__ == "__main__":
    run()
