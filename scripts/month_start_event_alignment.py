"""Compare prior-year product sales aligned by week or by holiday phase."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from dateutil.easter import easter
from month_start_calibration import KEYS, score
from month_start_pooled_mix import load_series
from month_start_product_mix import SELECTION_END


def event_comparator(day):
    week = day - pd.Timedelta(days=364)
    easter_day = pd.Timestamp(easter(day.year))
    if abs((day - easter_day).days) <= 14:
        return pd.Timestamp(easter(day.year - 1)) + (day - easter_day)
    christmas_year = day.year - 1 if day.month == 1 else day.year
    christmas = pd.Timestamp(year=christmas_year, month=12, day=25)
    if -28 <= (day - christmas).days <= 7:
        previous = pd.Timestamp(year=christmas_year - 1, month=12, day=25)
        return previous + (day - christmas)
    return week


def calculate(rows, dates, money):
    sales = np.diff(money, axis=1)
    difference = pd.Series(0.0, index=rows.index)
    for month, group in rows.groupby("month", sort=True):
        issue = pd.Timestamp(month)
        days = pd.date_range(issue, periods=issue.days_in_month)
        weekday = dates.get_indexer(days - pd.Timedelta(days=364))
        event = dates.get_indexer([event_comparator(date) for date in days])
        cutoff = dates.get_loc(issue)
        if (np.r_[weekday, event] < 0).any() or (np.r_[weekday, event] >= cutoff).any():
            raise ValueError("Historical comparators must precede issue date")
        known_weekday = sales[:, weekday].sum(axis=1)
        known_event = sales[:, event].sum(axis=1)
        if known_weekday.sum() <= 0 or known_event.sum() <= 0:
            continue
        recent_level = (money[:, cutoff] - money[:, cutoff - 84]) / 3
        reliable = recent_level / (recent_level + 100)
        amount = group.returns_units.sum()
        difference.loc[group.index] = (
            reliable
            * amount
            * (known_event / known_event.sum() - known_weekday / known_weekday.sum())
        )
    return difference


def evaluate(source, sales, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    products = rows["product"].unique()
    if (
        rows.empty
        or rows.duplicated(KEYS).any()
        or not rows.groupby("month").size().eq(len(products)).all()
    ):
        raise ValueError("Expected the same product cohort every month")
    dates, arrays = load_series(sales, products, enriched=False)
    difference = calculate(rows, dates, arrays[0])
    selection = rows.month.le(SELECTION_END)
    early = rows.loc[selection]
    anchor = rows.returns_units
    rank = anchor.groupby(rows.month).rank(method="first", ascending=False)
    budget = anchor.groupby(rows.month).transform("sum")
    baseline = (early.returns_units - early.actual_units).abs()
    chosen, best_gain, winner = None, 0, anchor.copy()
    for scope in ("all", "top481"):
        delta = difference if scope == "all" else difference.where(rank.le(481), 0)
        for weight in (0.25, 0.5):
            raw = (anchor + weight * delta).clip(lower=0)
            forecast = raw * budget / raw.groupby(rows.month).transform("sum")
            gain = baseline - (forecast.loc[selection] - early.actual_units).abs()
            robust = gain.sum() > max(0, gain.groupby(early.month).sum().max())
            wape, _ = score(early.actual_units, forecast.loc[selection])
            print(f"selection {scope}/{weight}: WAPE {wape:.4f}, robust {robust}")
            if robust and gain.sum() > best_gain:
                chosen, best_gain, winner = (scope, weight), gain.sum(), forecast
    print(f"Selected on earlier months: {chosen}")
    test = rows.loc[~selection]
    for name, forecast in (("reference", test.returns_units), ("selected", winner.loc[~selection])):
        wape, bias = score(test.actual_units, forecast)
        print(f"historical {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
    rows["event_units"] = winner
    rows[[*KEYS, "actual_units", "returns_units", "event_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
