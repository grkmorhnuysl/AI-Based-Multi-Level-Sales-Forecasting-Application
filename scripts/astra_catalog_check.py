"""Independent checks on the fixed catalog and repeat outputs, with no model fitting."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd


def verify(catalog, repeat):
    source = catalog.parent
    records = []
    seen = set()
    for year in range(2012, 2021):
        ledger = pd.read_csv(
            (source.parent if year <= 2016 else source) / f"{year}.csv",
            dtype={"item": str},
        )
        codes = set(ledger.item)
        if year >= 2018:
            with (
                np.load(catalog / f"{year}.npz") as first,
                np.load(repeat / f"{year}.npz") as second,
            ):
                ids = first["ids"]
                assert list(ids) == sorted(seen)
                np.testing.assert_array_equal(ids, second["ids"])
                assert int(first["launches"]) == len(codes - seen)
                cents = ledger.assign(cents=np.rint(ledger.cash * 100).astype("int64"))
                unknown = cents[~cents.item.isin(seen)].cents.sum() / 100
                np.testing.assert_allclose(first["unknown"], unknown, atol=1e-6, rtol=0)
                actual = (
                    cents.pivot(index="item", columns="month", values="cents")
                    .reindex(ids)
                    .fillna(0)
                    .to_numpy()
                    / 100
                )
                np.testing.assert_allclose(first["actual"], actual)
                np.testing.assert_array_equal(first["actual"], second["actual"])
                np.testing.assert_array_equal(first["life"], second["life"])
                with np.load(
                    source.parent / "fd75c880df1b6004" / "forward" / f"issue-{year}.npz"
                ) as core:
                    np.testing.assert_array_equal(core["ids"], ids[first["core"]])
                    np.testing.assert_array_equal(
                        core["local"], first["life"][first["core"]]
                    )
                for run, other, keys, base in [
                    (
                        catalog,
                        first,
                        ["seasonal", "fallback", "transfer", "life"],
                        "seasonal",
                    ),
                    (repeat, second, ["life", "repeat", "mean", "blend"], "life"),
                ]:
                    for key in keys:
                        for group, m in [
                            ("known", np.ones(len(ids), bool)),
                            ("added", ~first["core"]),
                        ]:
                            delta = other[key][m] - actual[m]
                            records.append(
                                {
                                    "run": run.name,
                                    "model": key,
                                    "group": group,
                                    "wape": 100 * abs(delta).sum() / actual[m].sum(),
                                    "n": delta.size,
                                    "ae": abs(delta).sum(),
                                    "se": (delta**2).sum(),
                                    "signed": delta.sum(),
                                    "sales": actual[m].sum(),
                                    "base": abs(other[base][m] - actual[m]).sum(),
                                }
                            )
        seen.update(codes)
    data = pd.DataFrame(records)
    for run in (catalog, repeat):
        tab = pd.read_csv(run / "board.csv")
        for (model, group), rows in data[data.run == run.name].groupby(
            ["model", "group"]
        ):
            result = tab[(tab.model == model) & (tab.group == group)].iloc[0]
            total = rows.sum(numeric_only=True)
            np.testing.assert_allclose(
                [result.avg, result.mae, result.rmse, result.bias, result.gain],
                [
                    rows.wape.mean(),
                    total.ae / total.n,
                    np.sqrt(total.se / total.n),
                    100 * total.signed / total.sales,
                    100 * (1 - total.ae / total.base),
                ],
                atol=1e-9,
                rtol=0,
            )
        print(run.name, "verified")
    return len(records)


if __name__ == "__main__":
    print(verify(Path(sys.argv[1]), Path(sys.argv[2])))
