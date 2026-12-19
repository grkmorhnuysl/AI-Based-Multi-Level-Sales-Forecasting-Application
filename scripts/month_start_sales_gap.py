"""Backtest whether unusually long gaps in invoicing inform month-start shares."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from month_start_calibration import KEYS, score
from month_start_product_mix import SELECTION_END
from product_month_start_revenue import load_sales


def state(cash, trading, stop):
    older = cash[:, stop - 84 : stop - 21]
    recent = cash[:, stop - 21 : stop]
    frequency = (older > 0).sum(axis=1)
    chance = (frequency + 1) / (trading[stop - 84 : stop - 21].sum() + 2)
    recent_days = trading[stop - 21 : stop]
    positive = recent > 0
    lag = positive[:, ::-1].argmax(axis=1)
    gap = np.cumsum(recent_days[::-1])[lag] - 1
    gap = np.where(positive.any(axis=1), gap, recent_days.sum())
    surprise = -gap * np.log1p(-chance)
    amount = older.sum(axis=1)
    active_level = np.maximum(10, (older.sum(axis=1) + recent.sum(axis=1)) * 30 / 84)
    pace = (recent.sum(axis=1) + 7) / (amount / 3 + 7)
    return pd.DataFrame(
        {
            "frequency": np.digitize(frequency, [6, 15, 30, 45]),
            "pace": np.digitize(pace, [0.35, 0.8, 1.3]),
            "surprise": np.digitize(surprise, [0.8, 1.7, 3]),
        }
    ), active_level


def factors(training, current, fields):
    groups = [*fields, "surprise"]
    base = training.groupby(fields).ratio.median()
    detail = training.groupby(groups).ratio.agg(["median", "size"])
    matching = detail.index.droplevel("surprise")
    regular = base.reindex(matching).to_numpy()
    ratio = ((detail["median"] + 0.1) / (regular + 0.1)).clip(0.25, 1.55)
    ratio = 1 + (ratio - 1) * detail["size"] / (detail["size"] + 75)
    index = pd.MultiIndex.from_frame(current[groups])
    selected = current.frequency.gt(0) & current.surprise.ge(2)
    return np.where(selected, ratio.reindex(index, fill_value=1), 1)


def estimate(cash, day):
    trading = np.any(cash[:, :day] > 0, axis=0)
    examples = []
    for past in range(84, day - 30 + 1, 7):
        sample, level = state(cash, trading, past)
        sample["ratio"] = cash[:, past : past + 30].sum(axis=1) / level
        examples.append(sample)
    history = pd.concat(examples, ignore_index=True)
    current, _ = state(cash, trading, day)
    return {
        "frequency": factors(history, current, ["frequency"]),
        "frequency_pace": factors(history, current, ["frequency", "pace"]),
    }, current.frequency.gt(0).to_numpy() & current.surprise.ge(2).to_numpy()


def generate(rows, cash, dates):
    forecasts = {"reference": rows.hurdle_units.copy()}
    headroom = pd.DataFrame({"flagged": False, "error": 0.0}, index=rows.index)
    for month, group in rows.groupby("month", sort=True):
        issue = pd.Timestamp(month)
        day = dates.get_loc(issue)
        actual = group.actual_units.to_numpy()
        reference = group.hurdle_units.to_numpy()
        revenue = cash[:, day : day + issue.days_in_month].sum(axis=1)
        np.testing.assert_allclose(revenue * 10_000, actual, atol=0.01, rtol=0)
        options, flagged = estimate(cash, day)
        reduced, prefix_flags = estimate(cash[:, :day], day)
        np.testing.assert_array_equal(flagged, prefix_flags)
        headroom.loc[group.index, "flagged"] = flagged
        headroom.loc[group.index, "error"] = np.where(
            flagged, abs(actual - reference), 0
        )
        rank = group.hurdle_units.rank(method="first", ascending=False).to_numpy()
        for method, adjustment in options.items():
            np.testing.assert_array_equal(adjustment, reduced[method])
            for limit in (481, len(group)):
                for gain in (0.25, 0.5):
                    revised = reference * (
                        1 + gain * np.where(rank <= limit, adjustment - 1, 0)
                    )
                    revised *= reference.sum() / revised.sum()
                    key = (method, limit, gain)
                    if key not in forecasts:
                        forecasts[key] = rows.hurdle_units.copy()
                    forecasts[key].loc[group.index] = revised
    return forecasts, headroom


def evaluate(source, sales, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        KEYS, ignore_index=True
    )
    if rows.empty or rows.duplicated(KEYS).any():
        raise ValueError("Expected unique product-month rows")
    products = rows["product"].unique()
    if any(
        not np.array_equal(group["product"], products)
        for _, group in rows.groupby("month")
    ):
        raise ValueError("Expected the same products in every month")
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    cash = load_sales(sales, products, dates)["revenue"]
    forecasts, headroom = generate(rows, cash, dates)
    selection = rows.loc[rows.month.le(SELECTION_END)]
    historical = rows.loc[rows.month.gt(SELECTION_END)]
    stable = ["reference"]
    selection_scores = {}
    for key, values in forecasts.items():
        result = score(selection.actual_units, values.loc[selection.index])
        selection_scores[key] = result[0]
        wins = all(
            score(panel.actual_units, values.loc[panel.index])[0]
            < score(panel.actual_units, panel.hurdle_units)[0]
            for month in selection.month.unique()
            for panel in [selection.loc[selection.month.ne(month)]]
        )
        if wins:
            stable.append(key)
        print(
            f"selection {key}: WAPE {result[0]:.4f}, bias {result[1]:+.4f}, stable={wins}"
        )
    winner = min(stable, key=selection_scores.get)
    for key in dict.fromkeys(("reference", winner)):
        result = score(historical.actual_units, forecasts[key].loc[historical.index])
        print(f"historical {key}: WAPE {result[0]:.4f}, bias {result[1]:+.4f}")
    for name, group in (("selection", selection), ("historical", historical)):
        ceiling = headroom.loc[group.index]
        print(
            f"{name} flagged {int(ceiling.flagged.sum())} rows, "
            f"at most {ceiling.error.sum() / group.actual_units.sum() * 100:.4f} WAPE points"
        )
    rows["candidate_units"] = forecasts[winner]
    rows[[*KEYS, "actual_units", "hurdle_units", "candidate_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
