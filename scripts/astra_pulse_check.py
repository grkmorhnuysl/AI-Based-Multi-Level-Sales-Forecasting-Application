"""Retrospective limits for multiplicative monthly corrections, never forecasting."""

import json
import numpy as np
import pandas as pd
from astra_days import ROOT, YEARS, digest, load_catalog
from astra_timing_data import load_labels
from astra_volume_check import profile_floor

PULSE = ROOT / "pulse" / "2407976167d98bab"
DAYS = ROOT / "days" / "39d212502bb3e3f2"


def limits(actual, pred, eligible, keys):
    minimum = 0.0
    peer = 0.0
    sizes = []
    unchanged = np.ones(len(keys), dtype=bool)
    for key in np.unique(keys):
        group = (keys == key) & eligible
        n = int(group.sum())
        if not key or n < 10:
            continue
        sizes.append(n)
        unchanged[group] = False
        y = actual[group]
        p = pred[group]
        minimum += profile_floor(y.T, p.T)
        den = p.sum(0) - p
        ratio = np.divide(y.sum(0) - y, den, out=np.ones_like(p), where=den > 0)
        peer += abs(y - p * ratio).sum()
    fixed = abs(actual[unchanged] - pred[unchanged]).sum()
    return (
        len(sizes),
        sum(sizes),
        100 * (fixed + minimum) / actual.sum(),
        100 * (fixed + peer) / actual.sum(),
    )


def run():
    panel, ids, hashes = load_catalog()
    labels = load_labels(hashes)
    rows = []
    for year in YEARS:
        cut = 12 * (year - 2012)
        for name, folder in (("pulse", PULSE), ("holiday", DAYS)):
            path = folder / f"{year}.npz"
            sha = (
                json.loads((folder / str(year) / "done.json").read_text())[str(path)]
                if folder == PULSE
                else json.loads(path.with_suffix(".json").read_text())
            )
            if digest(path) != sha:
                raise ValueError(path)
            with np.load(path) as z:
                y = z["actual"]
                p = z["repeat_tw"]
                m = (z["past"][:, -12:] > 0).sum(1) >= 9
                np.testing.assert_array_equal(z[name][~m], p[~m])
                np.testing.assert_array_equal(z["ids"], ids[panel[3, :, :cut].any(1)])
                if folder == PULSE:
                    baseline = p
                    actual = y
                else:
                    np.testing.assert_allclose(p, baseline, rtol=1e-6)
                    np.testing.assert_array_equal(y, actual)
                scores = pd.read_csv(folder / "origins.csv")
                e = z[name] - y
                r = scores[
                    (scores.group == "known")
                    & (scores.model == name)
                    & (scores.year == year)
                ].iloc[0]
                np.testing.assert_allclose(
                    [r.wape, r.bias, r.mae, r.rmse],
                    [
                        100 * abs(e).sum() / y.sum(),
                        100 * e.sum() / y.sum(),
                        abs(e).mean(),
                        np.sqrt(np.mean(e**2)),
                    ],
                )
                codes = z["ids"]
        info = (
            labels.loc[labels.month < cut]
            .sort_values("month")
            .drop_duplicates("item_no", keep="last")
            .set_index("item_no")
            [["category_code", "vendor_number"]]
            .reindex(codes, fill_value="")
        )
        info["company"] = "all"
        for col in ("company", "category_code", "vendor_number"):
            k, n, bound, peer = limits(y, p, m, info[col].to_numpy())
            rows.append(
                dict(
                    year=year,
                    group=col,
                    groups=k,
                    products=n,
                    reference=100 * abs(p - y).sum() / y.sum(),
                    floor=bound,
                    peer_scenario=peer,
                )
            )
    result = pd.DataFrame(rows)
    result.to_csv(DAYS / "retrospective.csv", index=False)
    print(result.round(4).to_string(index=False))


if __name__ == "__main__":
    run()
