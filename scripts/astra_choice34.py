"""Ex-post lower bounds only. No selected forecasts are saved or served."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from astra_rival33 import PLAIN, REF, digest, starts


def bounds(y, p):
    errors = np.abs(p - y)
    single = np.nansum(errors, axis=2).min(0).sum()
    cell = np.nansum(abs(np.clip(y, p.min(0), p.max(0)) - y))
    return single, cell


def run(dest):
    audit = json.loads((dest / "audit.json").read_text())
    for f, sha in audit["files"].items():
        if digest(Path(f)) != sha:
            raise ValueError(f)
    rows = []
    for group, months in starts():
        if len(months) != 12:
            continue
        name = f"{months[0]}.npz"
        with (
            np.load(dest / name) as z,
            np.load(REF / name) as ref,
            np.load(PLAIN / name) as prev,
        ):
            y = z["actual"]
            p = np.stack(
                [ref["middle"], prev["plain"], z["direct"], z["local"], z["rival"]]
            )
            if not np.isfinite(p).all():
                raise ValueError("Nonfinite")
            single, cell = bounds(y, p)
            total = np.nansum(y)
            rows.append(
                {
                    "start": str(months[0]),
                    "single": 100 * single / total,
                    "cell": 100 * cell / total,
                    "above_max": 100 * np.nansum(np.maximum(0, y - p.max(0))) / total,
                }
            )
    result = pd.DataFrame(rows)
    result.to_csv(dest / "diagnostic34.csv", index=False)
    (dest / "diagnostic34.json").write_text(
        json.dumps(
            {
                "id": "CER-CHOICE-34",
                "inputs": digest(dest / "audit.json"),
                "code": digest(Path(__file__)),
                "protocol": digest(Path("docs/ASTRA_CHOICE_PROTOCOL.md")),
                "diagnostic_only": True,
            },
            indent=2,
        )
    )
    print(result.iloc[:, 1:].mean())
    print((result.iloc[:, 1:3] <= 30).sum())


if __name__ == "__main__":
    run(Path(sys.argv[1]))
