"""Diagnostic lower bounds, never exported as deployable predictions."""

from datetime import UTC, datetime
from pathlib import Path
import json
import numpy as np
from astra_gbp import predict, read_sales, digest
from astra_report import metrics
from astra_volume_check import profile_floor
from app.forecast_jobs import locked_selection, EXPERIMENT

BASE = Path("artifacts/evaluations/astra/gbp/cbb6211b80d62e85")


def hull_error(actual, profiles):
    return np.abs(
        actual - np.clip(actual, np.min(profiles, axis=0), np.max(profiles, axis=0))
    )


def run():
    meta = json.loads((BASE / "manifest.json").read_text())
    for f, sha in meta["files"].items():
        if digest(Path(f)) != sha:
            raise ValueError(f)
    data = read_sales()
    canonical = meta["files"]["data/canonical/online_retail_II.csv"]
    locked = locked_selection(canonical, EXPERIMENT, "product", "revenue")
    if not locked or locked["method"] != "seasonal_naive":
        raise ValueError("Re-evaluate incumbent")
    codes, p, _ = predict(data[data.month < 12], "product")
    if len(codes) != 2403:
        raise ValueError("Changed cohort")
    a = (
        data.groupby(["product_id", "month"])
        .units.sum()
        .unstack(fill_value=0)
        .loc[codes, range(24)]
        .to_numpy()
        / 10000
    )
    y = a[:, 12:]
    with np.load(BASE / "product.npz") as z:
        np.testing.assert_array_equal(y, z["actual"])
        for k in ("common", "calendar"):
            np.testing.assert_allclose(p[k], z[k])
    models = dict(seasonal_naive=a[:, :12], common=p["common"], calendar=p["calendar"])
    out = dict(
        id="GBP-BOUND-29",
        source=canonical,
        train=meta["train"],
        validation=meta["validation"],
        test=None,
        incumbent=locked["method"],
        date=datetime.now(UTC).isoformat(),
        seed=42,
        files={
            str(k): digest(k)
            for k in (
                Path(__file__),
                BASE / "manifest.json",
                BASE / "product.npz",
                Path("docs/ASTRA_VARIANCE_PROTOCOL.md"),
                Path("backend/app/f09-selection.json"),
            )
        },
    )
    for name, q in models.items():
        out[name] = {
            **metrics(y, q),
            "rescale_floor": 100 * profile_floor(y, q) / y.sum(),
        }
    e = hull_error(y, list(models.values()))
    out.update(
        hull_wape=100 * e.sum() / y.sum(),
        hull_rmse=np.sqrt(np.mean(e**2)),
        extra_above=100
        * np.maximum(0, y - np.max(list(models.values()), axis=0)).sum()
        / y.sum(),
        zero_share=100 * e[y == 0].sum() / y.sum(),
        n=len(codes),
    )
    path = BASE.parent / "bounds29"
    path.mkdir(exist_ok=True)
    (path / "diagnostic.json").write_text(json.dumps(out, indent=2))
    print({k: v for k, v in out.items() if k not in ("files", "source")})


if __name__ == "__main__":
    run()
