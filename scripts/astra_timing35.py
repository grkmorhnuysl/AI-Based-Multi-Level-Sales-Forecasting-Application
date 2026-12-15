"""Event information diagnostics only. Do not expose any result as a forecast."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from astra_rival33 import digest, starts


def cases(y, p, threshold, prob, size):
    eligible = np.isfinite(y) & (threshold > 0)
    hit = eligible & (y > threshold)
    ix = np.flatnonzero(eligible)
    top = ix[np.argsort(-prob.ravel()[ix], kind="stable")[: hit.sum()]]
    chosen = np.zeros_like(hit)
    chosen.flat[top] = True
    return (
        {
            "base": p,
            "oracle_count": np.where(chosen, size, p),
            "oracle_time": np.where(hit, size, p),
            "oracle_amount": np.where(hit, y, p),
        },
        hit.sum(),
        (chosen & hit).sum(),
    )


def run(dest):
    audit = json.loads((dest / "audit.json").read_text())
    rows = []
    for _, months in starts():
        if len(months) != 12:
            continue
        path = dest / f"{months[0]}.npz"
        if digest(path) != audit["files"][str(path)]:
            raise ValueError(path)
        with np.load(path) as z:
            y = z["actual"]
            variants, events, correct = cases(
                y, z["local"], z["threshold"], z["local_p"], z["local_size"]
            )
            for name, p in variants.items():
                e = p - y
                rows.append(
                    {
                        "start": str(months[0]),
                        "case": name,
                        "events": events,
                        "correct": correct,
                        "actual": np.nansum(y),
                        "error": np.nansum(e),
                        "wape": 100 * np.nansum(abs(e)) / np.nansum(y),
                    }
                )
    df = pd.DataFrame(rows)
    df.to_csv(dest / "diagnostic35.csv", index=False)
    (dest / "diagnostic35.json").write_text(
        json.dumps(
            {
                "id": "CER-TIMING-35",
                "inputs": digest(dest / "audit.json"),
                "code": digest(Path(__file__)),
                "protocol": digest(Path("docs/ASTRA_TIMING35_PROTOCOL.md")),
                "diagnostic_only": True,
            },
            indent=2,
        )
    )
    g = df.groupby("case")
    board = g.wape.agg(["mean", "max"])
    board["passes"] = df.wape.le(30).groupby(df.case).sum()
    board["bias"] = 100 * g.error.sum() / g.actual.sum()
    board["correct"] = g.correct.sum()
    board["events"] = g.events.sum()
    print(board)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
