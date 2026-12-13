"""Run from project root with PYTHONPATH=backend. All amounts in 1/10000 GBP."""

from pathlib import Path

import pandas as pd
from app.day21_revenue import DAILY_METHOD, EARLY_METHOD, predict


def evaluate(method=EARLY_METHOD):
    daily_mode = method == DAILY_METHOD
    days = range(7, 29) if daily_mode else range(1, 22)
    target = 30 if daily_mode else 25
    root = Path("artifacts/evaluations")
    rows = pd.concat(
        [
            pd.read_csv(root / f"{name}-errors.csv", dtype={"product": str})
            for name in ("selection", "control")
        ]
    )
    sales = pd.read_csv(
        "data/canonical/online_retail_II.csv",
        usecols=["sale_date", "product_id", "revenue"],
        dtype={"product_id": str},
        parse_dates=["sale_date"],
    )
    sales = sales[sales.product_id.isin(rows["product"])].copy()
    sales["units"] = (sales.revenue * 10000).round().astype(int)
    daily = sales.groupby(["sale_date", "product_id"]).units.sum().reset_index()
    daily.sale_date = daily.sale_date.dt.date
    scores = []
    for month, group in rows.groupby("month"):
        start = pd.Timestamp(month).date()
        base = group.set_index("product").forecast_units.to_dict()
        actual = group.set_index("product").actual_units.sort_index()
        assert len(base) == len(group) == 2403
        truth = daily[
            daily.sale_date.map(lambda d, start=start: d.replace(day=1) == start)
        ]
        assert (
            truth.groupby("product_id")
            .units.sum()
            .reindex(actual.index, fill_value=0)
            .eq(actual)
            .all()
        )
        history = list(
            daily[
                daily.sale_date.between(
                    start.replace(year=start.year - 1), start.replace(day=days.stop - 1)
                )
            ].itertuples(index=False, name=None)
        )
        for day in days:
            result = predict(start, base, history, method=method, cutoff_day=day)
            error = pd.DataFrame(result).set_index("product").forecast_units - actual
            scores.append((month, day, actual.sum(), error.abs().sum(), error.sum()))
    frame = pd.DataFrame(
        scores, columns=["month", "day", "actual", "absolute", "signed"]
    )
    passing = set(days)
    for label, part in frame.groupby(frame.month >= "2011-06"):
        totals = part.groupby("day")[["actual", "absolute", "signed"]].sum()
        print("control" if label else "selection")
        rates = 100 * totals[["absolute", "signed"]].div(totals.actual, axis=0)
        print(rates)
        passing.intersection_update(
            rates.index[(rates.absolute <= target) & (rates.signed.abs() <= 5)]
        )
    print("First qualifying day across both periods:", min(passing, default=None))
    print("Passing days:", sorted(passing))
    frame.to_csv(
        root / ("daily-robust.csv" if daily_mode else "daily-tempo.csv"), index=False
    )


if __name__ == "__main__":
    evaluate()
