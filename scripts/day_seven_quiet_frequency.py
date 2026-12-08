"""Select quiet-product adjustments using only errors from earlier closes."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from verify_day_seven_target import KEYS, read_panel


def run(directory, sales_path, output):
    panel = read_panel(directory / "day-seven-high-value-joint.csv", "quiet")
    base = read_panel(directory / "day-seven-catboost-huber-increment.csv", "forecast")
    pd.testing.assert_frame_equal(panel[KEYS + ["actual", "observed"]],
                                  base[KEYS + ["actual", "observed"]])
    panel["forecast"] = base.forecast
    hurdle = pd.read_csv(directory / "day-seven-hurdle.csv", dtype={"product": str},
                         usecols=KEYS + ["actual", "observed", "direct_allocated", "hurdle1_allocated"])
    panel = panel.merge(hurdle, on=KEYS, how="left", validate="one_to_one", suffixes=("", "_old"))
    for col in ["actual", "observed"]:
        np.testing.assert_allclose(panel[col], panel[col + "_old"])
    sales = pd.read_csv(sales_path, usecols=["sale_date", "product_id", "revenue"],
                        dtype={"product_id": str}, parse_dates=["sale_date"])
    sales = sales.loc[sales.revenue.gt(0), ["product_id", "sale_date"]].drop_duplicates()
    methods = ["baseline", "weekly", "two_part"]
    past_loss = {}
    panel["selected"] = panel.forecast
    for method in methods:
        panel[method] = panel.forecast
    for month, rows in panel.groupby("month", sort=True):
        start = pd.Timestamp(month)
        prev = sales.loc[sales.sale_date.between(start - pd.Timedelta(days=84), start, inclusive="left")].copy()
        prev["week"] = (start - prev.sale_date).dt.days.sub(1) // 7
        active = prev.groupby("product_id").week.nunique()
        quiet = rows.loc[rows.observed.eq(0)].copy()
        quiet["regular"] = quiet["product"].map(active).fillna(0).ge(6)
        for regular, group in quiet.groupby("regular"):
            idx = group.index
            # Compare distribution within each group while preserving its total.
            candidates = {"baseline": group.forecast, "weekly": group.quiet,
                          "two_part": (group.forecast + 0.25 * (group.hurdle1_allocated - group.direct_allocated)).clip(lower=0)}
            loss = past_loss.setdefault(regular, dict.fromkeys(methods, 0.0))
            choice = min(methods, key=loss.get)
            for name, values in candidates.items():
                if name != "baseline":
                    values = values * (group.forecast.sum() / values.sum()) if values.sum() else group.forecast
                panel.loc[idx, name] = values
                loss[name] += (values - group.actual).abs().sum()
            panel.loc[idx, "selected"] = panel.loc[idx, choice]
            panel.loc[idx, "segment"] = "regular" if regular else "sparse"
            panel.loc[idx, "choice"] = choice
    panel.to_csv(output, index=False, mode="x")
    for segment, rows in panel.dropna(subset=["segment"]).groupby("segment"):
        print(segment, len(rows), {m: round(((rows.forecast - rows.actual).abs() -
              (rows[m] - rows.actual).abs()).sum(), 2) for m in [*methods, "selected"]})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ["directory", "sales_path", "output"]:
        parser.add_argument(arg, type=Path)
    run(**vars(parser.parse_args()))
