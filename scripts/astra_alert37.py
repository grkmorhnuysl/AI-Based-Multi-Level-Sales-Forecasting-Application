"""CER-ALERT-37: exact expected losses under assumed class-specific alert rates."""

import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
from astra_phase36 import PREV, ROOT, digest, starts
from astra_rival33 import REF


def terms(y, p, size, threshold):
    valid = np.isfinite(y) & (threshold > 0)
    event = valid & (y > threshold)
    err = p - y
    alt = size - y

    def sums(x):
        return np.array([np.nansum(abs(x)), np.nansum(x), np.nansum(x**2)])

    return np.stack(
        [
            sums(err),
            sums(alt[event]) - sums(err[event]),
            sums(alt[valid & ~event]) - sums(err[valid & ~event]),
        ]
    )


def run():
    dest = ROOT / "alert37"
    dest.mkdir(exist_ok=True)
    audit = PREV / "audit.json"
    hashes = json.loads(audit.read_text())["files"]
    arrays = []
    totals = []
    ref = []
    for _, months in starts():
        if len(months) != 12:
            continue
        name = f"{months[0]}.npz"
        for f in [PREV / name, REF / name]:
            if digest(f) != hashes[str(f)]:
                raise ValueError(f)
        with np.load(PREV / name) as z, np.load(REF / name) as r:
            y = z["actual"]
            arrays.append(terms(y, z["local"], z["local_size"], z["threshold"]))
            totals.append(np.nansum(y))
            err = r["middle"] - y
            ref.append([np.nansum(abs(err)), np.nansum(err**2)])
    base, hit, false = np.stack(arrays, axis=1)
    totals = np.array(totals)
    mae, se = np.sum(ref, axis=0)
    if not (hit[:, 0] < 0).all():
        raise ValueError("Nonmonotone hit effect")
    rows = []
    for fp in (0, 0.01, 0.05, 0.1):
        without = base + fp * false
        need = np.sort((without[:, 0] - 0.30 * totals) / -hit[:, 0])[23]
        for recall in (0.25, 0.5, 0.75, 1.0):
            ae, bias, squared = (without + recall * hit).T
            wape = 100 * ae / totals
            rows.append(
                {
                    "fpr": fp,
                    "recall": recall,
                    "mean": wape.mean(),
                    "passes": int((wape <= 30).sum()),
                    "min_recall_24": max(0, need),
                    "bias": 100 * bias.sum() / totals.sum(),
                    "mae_gain": 100 * (1 - ae.sum() / mae),
                    "mse_change": 100 * (squared.sum() / se - 1),
                }
            )
    df = pd.DataFrame(rows)
    df.to_csv(dest / "expected.csv", index=False)
    (dest / "manifest.json").write_text(
        json.dumps(
            {
                "id": "CER-ALERT-37",
                "date": datetime.now(UTC).isoformat(),
                "diagnostic_only": True,
                "files": {
                    str(f): digest(f)
                    for f in [
                        audit,
                        Path(__file__),
                        Path("docs/ASTRA_ALERT_PROTOCOL.md"),
                    ]
                },
            },
            indent=2,
        )
    )
    print(df.round(3).to_string(index=False))


if __name__ == "__main__":
    run()
