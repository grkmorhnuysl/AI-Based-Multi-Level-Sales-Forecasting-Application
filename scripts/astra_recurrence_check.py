"""Rebuild active-item models from truncated history and score frozen paths."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from astra_catalog_data import ROOT, load_catalog
from astra_catalog_report import bootstrap
from astra_iowa_data import digest
from astra_recurrence import MEAN, YEARS, budget, features

SOURCE = ROOT / "share" / "8d92b39d6a0ed3d1"


def train(history, path):
    entries = []
    for end in range(24, history.shape[-1], 3):
        prior = history[:, :, :end]
        present = prior[3].any(1)
        mask, x, s, l = features(prior[:, present])
        future = history[0, :, end : end + 12]
        i, j = np.where(np.isfinite(future[present][mask]))
        y = future[present][mask][i, j] / np.nansum(future, 0)[j] / l[i]
        entries.append((x[i, j], y, s[i]))
    a, b, w = [np.concatenate(seq) for seq in zip(*entries, strict=True)]
    dm = xgb.QuantileDMatrix(a, label=b, weight=w / w.mean(), nthread=2)
    model = xgb.train(MEAN, dm, 80)
    model.save_model(path)
    check = xgb.Booster()
    check.load_model(path)
    check.set_param({"nthread": 2})
    use, x, _, level = features(history)
    raw = check.inplace_predict(x.reshape(-1, x.shape[-1])).reshape(-1, 12)
    return use, raw * level[:, None] * budget(np.nansum(history[0], axis=0))


def run():
    panel, ids, hashes = load_catalog()
    config = json.loads((SOURCE / "manifest.json").read_text())
    assert config["source"] == {str(k): v for k, v in hashes.items()}
    for file, sha in config["files"].items():
        if digest(Path(file)) != sha:
            raise ValueError(file)
    data = []
    rows = []
    files = {}
    for year in YEARS:
        h = panel[:, :, : 12 * (year - 2012)]
        seen = h[3].any(1)
        path = SOURCE / f"verified-{year}.ubj"
        use, values = train(h[:, seen], path)
        with np.load(SOURCE / f"{year}.npz") as f:
            d = dict(f)
        data.append(d)
        np.testing.assert_array_equal(d["ids"], ids[seen])
        np.testing.assert_array_equal(use, d["take"])
        np.testing.assert_allclose(values, d["repeat_tw"][use], rtol=1e-12, atol=1e-8)
        np.testing.assert_array_equal(d["repeat_tw"][~use], d["risk_mix"][~use])
        np.testing.assert_array_equal(
            d["actual"], panel[0, seen, h.shape[2] : h.shape[2] + 12]
        )
        total = panel[0, seen, h.shape[2] : h.shape[2] + 12].sum()
        top = np.argsort(-np.nansum(h[0, seen, -12:], 1), kind="stable")[:10]
        for k in ("risk_mix", "seasonal", "repeat_tw", "repeat_sq", "tweedie"):
            errors = d[k] - d["actual"]
            masked = errors.copy()
            masked[top] = 0
            rows.append(
                {
                    "year": year,
                    "model": k,
                    "n": errors.size,
                    "abs": abs(errors).sum(),
                    "se": np.square(errors).sum(),
                    "signed": errors.sum(),
                    "total": total,
                    "wape": 100 * abs(errors).sum() / total,
                    "without10": 100
                    * abs(masked).sum()
                    / (total - d["actual"][top].sum()),
                    "worst_month": int(
                        (abs(errors).sum(0) / d["actual"].sum(0)).argmax() + 1
                    ),
                    "worst_wape": 100 * (abs(errors).sum(0) / d["actual"].sum(0)).max(),
                }
            )
        files[path.name] = digest(path)
        print(year, flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(SOURCE / "audit.csv", index=False)
    board = pd.read_csv(SOURCE / "board.csv").query("group=='known'").set_index("model")
    for k, r in df.groupby("model"):
        row = board.loc[k]
        np.testing.assert_allclose(
            [
                r.wape.mean(),
                r["abs"].sum() / r.n.sum(),
                np.sqrt(r.se.sum() / r.n.sum()),
                100 * r.signed.sum() / r.total.sum(),
            ],
            row[["avg", "mae", "rmse", "bias"]].to_numpy(float),
        )
    intervals = bootstrap(data, "known", ("tweedie", "repeat_tw"))
    print("Increment vs tweedie", intervals[:, 1])
    (SOURCE / "audit.json").write_text(
        json.dumps(
            {
                "models": files,
                "comparison": intervals[:, 1].tolist(),
                "code": digest(Path(__file__)),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    run()
