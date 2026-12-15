"""CER-SIZE-38. Paired path report and descriptive ROC on seen periods."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from astra_phase36 import PREV
from astra_rival33 import REF
from astra_size38 import PHASE, digest, starts


def recall_at(y, p, fpr):
    # Descriptive ROC staircase. Never split tied scores or export a threshold.
    order = np.argsort(-p, kind="stable")
    ends = np.r_[p[order][1:] != p[order][:-1], True]
    tp = y[order].cumsum()[ends]
    fp = (~y[order]).cumsum()[ends]
    return int(tp[fp <= fpr * (~y).sum()].max(initial=0))


def run(dest):
    checked = json.loads((PHASE / "audit.json").read_text())["files"]
    rows = []
    roc = []
    losses = []
    totals = []
    seconds = 0
    hashes = {}
    for group, months in starts():
        if len(months) != 12:
            continue
        name = f"{months[0]}.npz"
        for f in [PHASE / name, PREV / name, REF / name, dest / name]:
            hashes[str(f)] = digest(f)
            if f.parent != dest and hashes[str(f)] != checked[str(f)]:
                raise ValueError(f)
        with (
            np.load(PHASE / name) as ph,
            np.load(PREV / name) as prev,
            np.load(REF / name) as ref,
            np.load(dest / name) as z,
        ):
            np.testing.assert_array_equal(ph["own"], z["own"])
            y = prev["actual"]
            valid = np.isfinite(y) & (ph["threshold"] > 0)
            hit = valid & (y > ph["threshold"])
            seconds += float(z["seconds"])
            totals.append(np.nansum(y, 1))
            ae = []
            for key in ("middle", "own", "spike", "regular", "both"):
                pred = ref[key] if key == "middle" else z[key]
                err = pred - y
                ae.append(np.nansum(abs(err), 1))
                row = {
                    "start": str(months[0]),
                    "model": key,
                    "group": group,
                    "actual": np.nansum(y),
                    "n": np.isfinite(y).sum(),
                    "ae": np.nansum(abs(err)),
                    "error": np.nansum(err),
                    "se": np.nansum(err**2),
                    "wape": 100 * np.nansum(abs(err)) / np.nansum(y),
                    "events": hit.sum(),
                    "spike_ae": abs(err[hit]).sum(),
                }
                if key != "middle":
                    size = z["size1" if key in ("spike", "both") else "size0"]
                    row["size_ae"] = abs(size[hit] - y[hit]).sum()
                rows.append(row)
            losses.append(np.array(ae))
            for key in ("local", "own", "family"):
                for fpr in (0.01, 0.05):
                    roc.append(
                        {
                            "start": str(months[0]),
                            "model": key,
                            "fpr_cap": fpr,
                            "n": hit.sum(),
                            "tp": recall_at(hit[valid], ph[key + "_p"][valid], fpr),
                        }
                    )
    df = pd.DataFrame(rows)
    df.to_csv(dest / "origins.csv", index=False)
    r = pd.DataFrame(roc)
    r.to_csv(dest / "roc_diagnostic.csv", index=False)
    r = r.groupby(["model", "fpr_cap"]).sum(numeric_only=True)
    print(r.tp / r.n)
    g = df.groupby("model")
    s = g.sum(numeric_only=True, min_count=1)
    board = g.wape.agg(["mean", "std", "max"])
    board["passes"] = df.wape.le(30).groupby(df.model).sum()
    board["bias"] = 100 * s.error / s.actual
    board["mae"] = s.ae / s.n
    board["rmse"] = np.sqrt(s.se / s.n)
    board["gain"] = 100 * (1 - board.mae / board.loc["middle", "mae"])
    board["size_mae"] = s.size_ae / s.events
    board["spike_mae"] = s.spike_ae / s.events
    draws = np.random.default_rng(42).multinomial(194, np.full(194, 1 / 194), size=2000)
    denom = draws @ np.array(totals).T
    errors = np.stack(losses, axis=1)
    for k, err in zip(df.model.unique(), errors, strict=True):
        diff = (100 * (draws @ (err - errors[1]).T) / denom).mean(1)
        board.loc[k, ["lo", "hi"]] = np.quantile(diff, [0.025, 0.975])
    board.to_csv(dest / "board.csv")
    (dest / "audit.json").write_text(
        json.dumps(
            {"files": hashes, "seconds": seconds, "code": digest(Path(__file__))},
            indent=2,
        )
    )
    print(board.round(5).to_string(), seconds)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
