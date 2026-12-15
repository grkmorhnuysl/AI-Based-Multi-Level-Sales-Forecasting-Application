"""Summarize completed checkpoints without refitting."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from astra_report import metrics


def paired(y, p, ref):
    rng = np.random.default_rng(42)
    dif = (abs(p - y) - abs(ref - y)).sum(1)
    totals = y.sum(1)
    idx = rng.integers(len(y), size=(2000, len(y)))
    return np.quantile(100 * dif[idx].sum(1) / totals[idx].sum(1), [0.025, 0.975])


def coverage(dest, dc):
    rows = []
    for start, d in zip(
        pd.period_range("2016-02", periods=13, freq="M"), dc, strict=True
    ):
        y = d["y"]
        error = abs(d["updated"] - y).sum(axis=1)
        base = abs(d["reference"] - y)
        inactive = y[:, -3:].sum(1) == 0
        prior = d["reference"][:, -3:].sum(1) == 0
        rows.append(
            {
                "origin": str(start),
                "inactive": inactive.sum(),
                "known": len(y),
                "inactive_error": error[inactive].sum(),
                "flagged_inactive_error": error[inactive & prior].sum(),
                "total_error": error.sum(),
                "first_error": base[:, 0].sum(),
                "base_error": base.sum(),
                "outside": float(d["outside"]),
                "open_share": float(d["open_share"]),
            }
        )
    df = pd.DataFrame(rows)
    df["inactive_fraction"] = df.inactive_error / df.total_error
    df["max_gain"] = df.first_error / df.base_error
    df.to_csv(dest / "coverage.csv", index=False)
    print("first month ceiling", df.first_error.sum() / df.base_error.sum())
    print(df.iloc[-1])


def report(dest):
    rows = []
    items = []
    dc = []
    for key in [
        "product",
        "customer",
        *pd.period_range("2016-02", periods=13, freq="M"),
    ]:
        with np.load(dest / f"{key}.npz") as z:
            d = dict(z)
        y = d["y"]
        gbp = isinstance(key, str)
        groups = {
            "full": slice(None),
            "first": slice(1),
            "rest": slice(1, None),
            "h1-3": slice(3),
            "h4-6": slice(3, 6),
            "h7-12": slice(6, None),
        }
        if gbp:
            models = [
                "reference",
                "single",
                "split",
                "blend",
                "oracle_amount",
                "oracle_shape",
                "oracle_both",
            ]
            print(
                key,
                len(y),
                d["threshold"],
                d["shares"],
                d["actual_large"].sum() / y.sum(),
                d["seconds"],
            )
            volume = d["hist"].sum(1)
            high = volume >= np.quantile(volume, 0.9)
        else:
            models = ["reference", "removed", "updated"]
            dc.append(d)
            np.testing.assert_allclose(d["updated"][:, 1:], d["reference"][:, 1:])
        for model in models:
            p = d[model]
            assert p.shape == y.shape and np.isfinite(p).all() and (p >= 0).all()
            for group, s in groups.items():
                stats = metrics(y[:, s], p[:, s])
                if gbp and group == "full":
                    lo, hi = paired(y, p, d["reference"])
                    stats.update(low=lo, high=hi)
                rows.append((str(key), model, group, stats))
            if gbp:
                for group, mask in [
                    ("top10", high),
                    ("other", ~high),
                    ("sparse", (d["hist"] > 0).sum(1) <= 8),
                ]:
                    rows.append((key, model, group, metrics(y[mask], p[mask])))

            for i, k in enumerate(d["keys"]):
                items.append((str(key), model, k, *metrics(y[i], p[i]).values()))
    coverage(dest, dc)
    table = pd.DataFrame(
        [{"origin": o, "model": m, "group": g, **v} for o, m, g, v in rows]
    )
    table.to_csv(dest / "metrics.csv", index=False)
    pd.DataFrame(items, columns=["origin", "model", "id", *metrics(y, y)]).to_csv(
        dest / "series.csv", index=False
    )
    print(
        table[(table.group == "full") & table.origin.isin(["product", "customer"])]
        .round(3)
        .to_string(index=False)
    )
    print(
        "open/outside/time",
        np.mean([a["open_share"] for a in dc]),
        [float(a["outside"]) for a in dc],
        sum(a["seconds"] for a in dc),
    )
    for m in models:
        w = table[
            (table.group == "full")
            & (table.model == m)
            & table.origin.str.startswith("20")
        ].wape
        print(m, w.mean(), w.std(), w.max(), (w <= 30).sum())
        for group in ["full", "first", "rest"]:
            s = groups[group]
            y, p = [np.concatenate([a[k][:, s] for a in dc]) for k in ("y", m)]
            print(group, np.round(list(metrics(y, p).values()), 3))


if __name__ == "__main__":
    report(Path(sys.argv[1]))
