"""Closed historical paths for prequential model combination."""

import json
import time
from pathlib import Path
import numpy as np
from astra_phase import fit_schedule, allocate, ROOT, load_catalog, digest
from astra_recurrence_check import train
from astra_volume import predict

BASE = ROOT / "variance" / "inner"
FILES = [
    Path(__file__),
    Path("docs/ASTRA_VARIANCE_PROTOCOL.md"),
    *[
        Path(f"scripts/astra_{k}.py")
        for k in (
            "recurrence_check",
            "recurrence",
            "volume",
            "annual",
            "phase",
            "quantity",
            "catalog_data",
            "share",
            "catalog",
            "iowa",
            "repeat",
            "iowa_data",
        )
    ],
]


def risk(h):
    s = h[0, :, -12:].std(1)
    if not np.isfinite(s).all():
        raise ValueError("Invalid history")
    return np.divide(s, s + s.mean(), out=np.zeros_like(s), where=s > 0)


def build():
    panel, ids, hashes = load_catalog()
    for c in range(36, 63, 3):
        folder = BASE / str(c)
        folder.mkdir(exist_ok=True, parents=True)
        done = folder / "done.json"
        target = folder / "paths.npz"
        if done.exists():
            verify(folder, hashes)
            continue
        start = time.perf_counter()
        h = panel[:, :, :c]
        known = h[3].any(1)
        h = h[:, known]
        use, monthly = train(h, folder / "monthly.ubj")
        m, totals, _ = predict(h, c, folder / "annual.ubj")
        np.testing.assert_array_equal(m, use)
        base = allocate(totals["price3"], monthly)
        variants = []
        for phase in range(3):
            active, qty, _ = fit_schedule(h, c, phase, folder / f"{phase}.ubj")
            np.testing.assert_array_equal(active, m)
            variants.append(allocate(totals["price3"], qty))
        x = np.stack([base, np.mean(variants, axis=0), monthly], axis=2)
        np.savez_compressed(
            target,
            x=x,
            risk=risk(h[:, m]),
            ids=ids[known][m],
            y=panel[0, known, c : c + 12][m],
            seconds=time.perf_counter() - start,
        )
        files = [*FILES, target, *folder.glob("*.ubj")]
        done.write_text(
            json.dumps(
                dict(source=hashes, files={str(f): digest(f) for f in files}), indent=2
            )
        )
        print(c, round(time.perf_counter() - start, 1), flush=True)


def verify(folder, hashes):
    meta = json.loads((folder / "done.json").read_text())
    if meta["source"] != {str(k): v for k, v in hashes.items()}:
        raise ValueError("Ledger changed")
    for name, sha in meta["files"].items():
        if digest(Path(name)) != sha:
            raise ValueError(name)


if __name__ == "__main__":
    build()
