"""Rebuild each frozen forecast independently, then issue a research-only 2021 vintage."""

import json
import sys
from pathlib import Path

import numpy as np
import xgboost as xgb
from astra_iowa import PARAMS, features, load
from astra_iowa_data import digest


def fit(panel):
    samples = []
    for end in range(12, panel.shape[-1], 3):
        x, s, _, _ = features(panel[:, :, :end])
        y = panel[0, :, end : end + 12]
        samples.append(
            (
                x[:, : y.shape[1]].reshape(-1, x.shape[2]),
                (y / s[:, None]).flatten(),
                np.repeat(s, y.shape[1]),
            )
        )
    x, y, w = [np.concatenate(z) for z in zip(*samples, strict=True)]
    dm = xgb.DMatrix(x, label=y, weight=w / w.mean(), nthread=2)
    return xgb.train(
        {**PARAMS, "objective": "reg:quantileerror", "quantile_alpha": 0.5}, dm, 80
    )


def combine(model, panel, weight):
    x, s, base, _ = features(panel)
    f = model.inplace_predict(x.reshape(-1, x.shape[2])).reshape(base.shape)
    return base + weight[:, None] * (s[:, None] * np.maximum(0, f) - base)


def run(root):
    panel, ids, _, _ = load()
    archive = []
    for month in json.loads((root / "manifest.json").read_text())["validation"]:
        with np.load(root / f"{month}.npz") as f:
            archive.append(
                [
                    f[k][:, -1:] if archive else f[k]
                    for k in ["actual", "seasonal", "store50"]
                ]
            )
    y, b, a = np.concatenate(archive, axis=2)
    assert y.shape == (2166, 36)
    # Least-squares coefficient of the change relative to seasonal.
    num = ((y - b) * (a - b)).sum(1)
    den = ((a - b) ** 2).sum(1)
    g = np.clip(num.sum() / den.sum(), 0, 1)
    weight = (
        np.clip(np.divide(num, den, out=np.full_like(num, g), where=den > 0), 0, 1) * 36
        + 12 * g
    ) / 48
    out = Path("artifacts/models/astra-iowa")
    out.mkdir(exist_ok=True, parents=True)
    for year in range(2018, 2022):
        with np.load(root / "forward" / f"ledger-{year - 1}.npz") as ledger:
            np.testing.assert_array_equal(ids, ledger["ids"])
            panel = np.concatenate([panel, ledger["panel"]], axis=2)
        model = fit(panel)
        path = out / f"{year}.ubj"
        model.save_model(path)
        restored = xgb.Booster()
        restored.load_model(path)
        pred = combine(restored, panel, weight)
        if year < 2021:
            with np.load(root / "forward" / f"issue-{year}.npz") as issued:
                np.testing.assert_array_equal(pred, issued["local"])
                np.testing.assert_array_equal(panel[0], issued["past"])
        print(year, digest(path), flush=True)
    np.savez_compressed(out / "weights.npz", ids=ids, weight=weight)
    data = {
        "model": "IA-FWD-03",
        "currency": "USD",
        "origin": "2021-01",
        "research_only": True,
        "products": {
            k: [round(float(v), 2) for v in row]
            for k, row in zip(ids, pred, strict=True)
        },
    }
    target = out / "2021.json"
    target.write_text(json.dumps(data, allow_nan=False, separators=(",", ":")))
    print("Export", digest(target), flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
