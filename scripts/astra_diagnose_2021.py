"""Post-score diagnostics only. No refitting or selection."""

import numpy as np
import pandas as pd
from astra_score_2021 import ROOT, NAMES, verify


def diagnose():
    verify()
    with np.load(ROOT / "issue.npz") as z, np.load(ROOT / "actual.npz") as t:
        np.testing.assert_array_equal(z["ids"], t["ids"])
        y = t["actual"]
        items = pd.DataFrame(
            dict(item=z["ids"], active=z["active"], core=z["core"], revenue=y.sum(1))
        )
        months = pd.DataFrame(
            dict(month=np.arange(1, 13), revenue=y.sum(0), positive=(y > 0).sum(0))
        )
        for key in NAMES:
            e = z[key] - y
            items[key + "_mae"] = abs(e).mean(1)
            items[key + "_net"] = e.sum(1)
            months[key + "_wape"] = 100 * abs(e).sum(0) / y.sum(0)
            months[key + "_bias"] = 100 * e.sum(0) / y.sum(0)
            level = abs(e.sum(1)).sum()
            print(
                key,
                "annual, cancellation, monthly sd",
                100 * level / y.sum(),
                100 * (abs(e).sum() - level) / y.sum(),
                months[key + "_wape"].std(ddof=0),
            )
        delta = items.repeat_tw_mae - items.risk_mix_mae
        print("wins/losses", (delta < 0).sum(), (delta > 0).sum())
        for window in (slice(0, 6), slice(6, 12)):
            print(
                "extra absolute USD",
                (abs(z["repeat_tw"] - y) - abs(z["risk_mix"] - y))[:, window].sum(),
            )
        items.to_csv(ROOT / "products.csv", index=False)
        months.to_csv(ROOT / "months.csv", index=False)
        print(months.round(2).to_string(index=False))


if __name__ == "__main__":
    diagnose()
