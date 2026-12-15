"""Quarter-offset sensitivity of the paired change. Shared seasonal fallback."""

import json
import hashlib
from datetime import datetime, UTC
from pathlib import Path
import numpy as np
import pandas as pd
from astra_annual import forecast, allocate
from astra_volume import predict, load_catalog, ROOT, digest, MEAN

CUTS = list(range(63, 96, 3))
CUTS = [c for c in CUTS if c % 12]


def run():
    panel, ids, hashes = load_catalog()
    files = [
        Path(__file__),
        Path("docs/ASTRA_OFFSET_PROTOCOL.md"),
        *[
            Path(f"scripts/astra_{n}.py")
            for n in (
                "annual",
                "volume",
                "recurrence",
                "recurrence_check",
                "catalog",
                "catalog_data",
                "iowa",
                "iowa_data",
                "share",
                "repeat",
            )
        ],
    ]
    conf = dict(
        id="IA-OFFSET-20",
        dataset="Iowa USD",
        source=hashes,
        train="2012-01 to prior month",
        test=None,
        validation=CUTS,
        params=MEAN,
        rounds=80,
        models=["repeat_tw", "annual", "price3"],
        features="IA-VOLUME-19 with seasonal fallback",
        files={str(f): digest(f) for f in files},
    )
    dest = (
        ROOT
        / "offset"
        / hashlib.sha256(json.dumps(conf, sort_keys=True).encode()).hexdigest()[:16]
    )
    dest.mkdir(parents=True, exist_ok=True)
    print(dest, flush=True)
    if not (dest / "manifest.json").exists():
        (dest / "manifest.json").write_text(
            json.dumps(dict(conf, date=datetime.now(UTC).isoformat()), indent=2)
        )
    records = []
    for cut in CUTS:
        path = dest / str(cut)
        path.mkdir(exist_ok=True)
        target = path / "paths.npz"
        done = path / "done.json"
        if not done.exists():
            h = panel[:, :, :cut]
            seen = h[3].any(1)
            h = h[:, seen]
            active, p, t = forecast(h, cut, path)
            m, v, u = predict(h, cut, path / "volume.ubj")
            out = {}
            for key in ("repeat_tw", "annual"):
                out[key] = h[0, :, -12:].copy()
                out[key][active] = p[key]
            out["price3"] = out["annual"].copy()
            out["price3"][m] = allocate(v["price3"], out["repeat_tw"][m])
            np.savez_compressed(
                target,
                **out,
                ids=ids[seen],
                times=t + u,
                actual=panel[0, seen, cut : cut + 12],
            )
            done.write_text(
                json.dumps({str(f): digest(f) for f in [target, *path.glob("*.ubj")]})
            )
        for f, sha in json.loads(done.read_text()).items():
            if digest(Path(f)) != sha:
                raise ValueError(f)
        with np.load(target) as z:
            row = dict(
                start=str(pd.Period("2012-01", freq="M") + cut),
                seconds=z["times"].sum(),
                n=z["actual"].size,
            )
            for k in conf["models"]:
                e = z[k] - z["actual"]
                row[k] = 100 * abs(e).sum() / z["actual"].sum()
                row[k + "_sse"] = (e**2).sum()
            row["delta"] = row["price3"] - row["repeat_tw"]
            records.append(row)
            print(row["start"], row["delta"], flush=True)
    df = pd.DataFrame(records)
    df.to_csv(dest / "offset.csv", index=False)
    print(
        df.delta.mean(),
        (df.delta < 0).sum(),
        [np.sqrt(df[k + "_sse"].sum() / df.n.sum()) for k in conf["models"]],
    )


if __name__ == "__main__":
    run()
