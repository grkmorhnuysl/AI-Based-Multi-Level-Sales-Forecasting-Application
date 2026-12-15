"""Out-of-fold risk-dependent blends of three fixed-origin revenue models."""

from pathlib import Path
from datetime import UTC, datetime
import time
import json
import hashlib
import numpy as np
import pandas as pd
import scipy
from scipy.optimize import minimize
from astra_inner import BASE, verify, risk, digest, load_catalog
from astra_phase_check import DEST
from astra_catalog_report import report
from astra_offset import CUTS

MEMBERS = ("price3", "phase", "repeat_tw")
NAMES = (*MEMBERS, "risk_mix", "global_mix", "variance")


def matrix(x, r, adaptive):
    delta = x[:, :, 1:] - x[:, :, :1]
    if adaptive:
        weight = r[:, None, None]
        delta = np.concatenate([delta * (1 - weight), delta * weight], axis=2)
    return delta.reshape(-1, delta.shape[2])


def fit(records, cut, adaptive):
    ends = sorted(t for t in records if t + 12 <= cut)
    if not ends:
        raise ValueError("No complete origins")
    blocks = []
    for t in ends:
        x, r, y = records[t]
        if x.shape != (len(r), 12, 3) or y.shape != x.shape[:2]:
            raise ValueError("Incomplete path")
        blocks.append((matrix(x, r, adaptive), (x[:, :, 0] - y).ravel()))
    a, e = [np.concatenate(z) for z in zip(*blocks, strict=True)]
    l1 = abs(e).sum()
    l2 = e @ e
    if not np.isfinite(a).all() or not np.isfinite(e).all():
        raise ValueError("Missing training data")
    zero = np.zeros(a.shape[1])
    if not l1 or not l2:
        return zero, ends, "perfect"

    def objective(w):
        err = e + a @ w
        return 0.5 * (abs(err).sum() / l1 + err @ err / l2), a.T @ (
            0.5 * np.sign(err) / l1 + err / l2
        )

    def constraint(w):
        return 1 - w.reshape(-1, 2).sum(1)

    sol = minimize(
        objective,
        zero,
        jac=True,
        method="SLSQP",
        bounds=[(0, 1)] * len(zero),
        constraints={"type": "ineq", "fun": constraint},
        options={"ftol": 1e-11, "maxiter": 150},
    )
    if not sol.success or sol.fun > 1 or np.min(constraint(sol.x)) < -1e-8:
        return zero, ends, "fallback"
    w = sol.x.reshape(-1, 2)
    return (w / np.maximum(1, w.sum(1, keepdims=True))).ravel(), ends, "fit"


def blend(x, r, w):
    return x[:, :, 0] + (matrix(x, r, len(w) == 4) @ w).reshape(x.shape[:2])


def run():
    panel, ids, hashes = load_catalog()
    files = [
        Path(__file__),
        Path("docs/ASTRA_VARIANCE_PROTOCOL.md"),
        Path("scripts/astra_catalog_report.py"),
        DEST / "manifest.json",
    ]
    records = {}
    for c in range(36, 63, 3):
        folder = BASE / str(c)
        verify(folder, hashes)
        files.append(folder / "done.json")
        with np.load(folder / "paths.npz") as z:
            active = (panel[0, :, c - 12 : c] > 0).sum(1) >= 9
            np.testing.assert_array_equal(z["ids"], ids[active])
            np.testing.assert_array_equal(z["y"], panel[0, active, c : c + 12])
            records[c] = z["x"], z["risk"], z["y"]
    paths = {}
    for c in range(63, 97, 3):
        name = str(c if c % 12 else c // 12 + 2012)
        f = DEST / f"{name}.npz"
        if digest(f) != f.with_suffix(".sha256").read_text():
            raise ValueError(f)
        paths[c] = f
        files.append(f)
    meta = dict(
        id="IA-VARIANCE-28",
        dataset="Iowa USD",
        source=hashes,
        models=NAMES,
        members=MEMBERS,
        train="expanding from 2012, full OOF years from 2015",
        validation=list(paths),
        test=None,
        seed=42,
        features="trailing dollar volatility",
        loss="0.5 relative L1 + 0.5 relative squared error",
        versions=[np.__version__, scipy.__version__],
        files={str(f): digest(f) for f in files},
    )
    dest = (
        BASE.parent
        / hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()[:16]
    )
    dest.mkdir(exist_ok=True)
    print(dest, flush=True)
    manifest = dest / "manifest.json"
    if not manifest.exists():
        manifest.write_text(
            json.dumps(dict(meta, date=datetime.now(UTC).isoformat()), indent=2)
        )
    rows = []
    for c, f in paths.items():
        target = dest / f.name
        done = target.with_suffix(".json")
        known = panel[3, :, :c].any(1)
        with np.load(f) as z:
            np.testing.assert_array_equal(ids[known], z["ids"])
            m = z["use"]
            x = np.stack([z[k][m] for k in MEMBERS], axis=2)
            r = risk(panel[:, known, :c][:, m])
            if not done.exists():
                start = time.perf_counter()
                d = {k: z[k] for k in ("ids", "use", *MEMBERS)}
                log = {}
                for name in ("global_mix", "variance"):
                    w, ends, status = fit(records, c, name == "variance")
                    d[name] = d["price3"].copy()
                    d[name][m] = blend(x, r, w)
                    log[name] = dict(weights=w.tolist(), train=ends, status=status)
                if c not in CUTS:
                    d.update(
                        {
                            k: z[k]
                            for k in (
                                "risk_mix",
                                "unknown",
                                "launches",
                                "past",
                                "core",
                                "recent",
                            )
                        }
                    )
                np.savez_compressed(
                    target, **d, actual=z["actual"], seconds=time.perf_counter() - start
                )
                done.write_text(json.dumps(dict(log, sha=digest(target)), indent=2))
        if digest(target) != json.loads(done.read_text())["sha"]:
            raise ValueError(target)
        with np.load(target) as z:
            y = z["actual"]
            np.testing.assert_allclose(y, panel[0, known, c : c + 12], atol=1e-6)
            records[c] = x, r, y[m]
            for k in NAMES:
                if k not in z.files:
                    continue
                e = z[k] - y
                rows.append(
                    dict(
                        cut=c,
                        offset=c in CUTS,
                        model=k,
                        n=y.size,
                        ae=abs(e).sum(),
                        se=(e**2).sum(),
                        sales=y.sum(),
                        net=e.sum(),
                        wape=100 * abs(e).sum() / y.sum(),
                    )
                )
        print(c, flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(dest / "checks.csv", index=False)
    report(dest, NAMES)


if __name__ == "__main__":
    run()
