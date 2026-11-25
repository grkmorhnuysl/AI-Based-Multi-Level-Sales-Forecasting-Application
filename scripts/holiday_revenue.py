"""Apply public England/Wales holiday counts to the existing monthly SKU forecasts."""

import argparse
from pathlib import Path

import pandas as pd

# Dates falling in the 12 issue months or their year-ago comparators.
HOLIDAYS = pd.to_datetime(
    [
        "2009-12-25",
        "2009-12-28",
        "2010-01-01",
        "2010-04-02",
        "2010-04-05",
        "2010-05-03",
        "2010-05-31",
        "2010-08-30",
        "2010-12-27",
        "2010-12-28",
        "2011-01-03",
        "2011-04-22",
        "2011-04-25",
        "2011-04-29",
        "2011-05-02",
        "2011-05-30",
        "2011-08-29",
    ]
)


def open_share(month):
    days = pd.bdate_range(month.start_time, month.end_time)
    return 1 - days.isin(HOLIDAYS).mean()


def evaluate(path):
    rows = pd.read_csv(path)
    assert len(rows) == 14418 and not rows.duplicated(["product", "month"]).any()
    for month, group in rows.groupby("month"):
        period = pd.Period(month, freq="M")
        scale = open_share(period) / open_share(period - 12)
        pred = group.forecast_units
        rows.loc[group.index, "calendar"] = pred * scale
        # Retrospective lower bound for any single nonnegative scalar per month.
        positive = group[pred > 0].copy()
        positive["ratio"] = positive.actual_units / positive.forecast_units
        positive = positive.sort_values("ratio")
        median = positive.loc[
            positive.forecast_units.cumsum() >= positive.forecast_units.sum() / 2,
            "ratio",
        ].iloc[0]
        rows.loc[group.index, "oracle"] = pred * median
    for name in ["forecast_units", "calendar", "oracle"]:
        error = rows[name] - rows.actual_units
        print(
            name,
            "WAPE",
            100 * error.abs().sum() / rows.actual_units.sum(),
            "bias",
            100 * error.sum() / rows.actual_units.sum(),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("errors", type=Path)
    evaluate(parser.parse_args().errors)
