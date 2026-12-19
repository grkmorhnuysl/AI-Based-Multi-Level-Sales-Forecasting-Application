"""Compare monthly issue dates with updates using sales posted before each issue."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

DEFAULT_CUTOFFS = (0, 3, 7, 10, 14, 21)


def evaluate(sales, selection, control, days=DEFAULT_CUTOFFS):
    if not days or any(day < 0 or day > 28 for day in days) or len(set(days)) != len(days):
        raise ValueError("Expected distinct cutoff days between 0 and 28")
    rows = pd.concat([pd.read_csv(p, dtype={"product": str}) for p in (selection, control)])
    products = sorted(rows["product"].unique())
    if rows.duplicated(["product", "month"]).any() or len(rows) != len(products) * 12:
        raise ValueError("Expected one forecast per product and month")
    frame = pd.read_csv(
        sales, usecols=["sale_date", "product_id", "revenue"], dtype={"product_id": str}
    )
    frame = frame[frame.product_id.isin(products)].copy()
    frame["month"] = frame.sale_date.str[:7]
    frame["day"] = frame.sale_date.str[8:10].astype(int)
    daily = frame.groupby(["month", "product_id", "day"]).revenue.sum().unstack(fill_value=0)
    forecasts = []
    for month, group in rows.groupby("month"):
        first_prior_month = str(pd.Period(month, freq="M") - 12)
        invoice_month = daily.index.get_level_values("month")
        history = daily.loc[(invoice_month >= first_prior_month) & (invoice_month < month)]
        # Prior cumulative revenue shares by product, shrunk towards the cohort share.
        historical_total = history.sum(axis=1).groupby(level="product_id").sum()
        target = daily.loc[month].reindex(group["product"], fill_value=0)
        actual = group.actual_units.to_numpy() / 10000
        np.testing.assert_allclose(target.sum(axis=1), actual, atol=0.0001)
        baseline = group.forecast_units.to_numpy() / 10000
        for day in days:
            observed = target.loc[:, target.columns <= day].sum(axis=1).to_numpy()
            historical_early = (
                history.loc[:, history.columns <= day].sum(axis=1).groupby(level="product_id").sum()
            )
            overall_share = historical_early.sum() / historical_total.sum()
            share = (
                ((historical_early + 2000 * overall_share) / (historical_total + 2000))
                .reindex(group["product"], fill_value=overall_share)
                .to_numpy()
            )
            # Keep the original forecast for the remaining fraction, add booked sales.
            forecast = observed + (1 - share) * baseline
            for product, truth, pred in zip(group["product"], actual, forecast, strict=True):
                forecasts.append((month, product, day, truth, pred))
    result = pd.DataFrame(
        forecasts, columns=["month", "product", "observed_days", "actual", "forecast"]
    )
    result["error"] = result.forecast - result.actual
    for name, partition in result.groupby(
        np.where(result.month <= "2011-05", "selection", "control")
    ):
        for day, group in partition.groupby("observed_days"):
            print(
                name,
                day,
                "WAPE",
                100 * group.error.abs().sum() / group.actual.sum(),
                "bias",
                100 * group.error.sum() / group.actual.sum(),
            )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("sales", "selection", "control", "output"):
        parser.add_argument(argument, type=Path)
    parser.add_argument("--days", type=int, nargs="+", default=DEFAULT_CUTOFFS)
    args = parser.parse_args()
    evaluate(args.sales, args.selection, args.control, args.days).to_csv(
        args.output, index=False, mode="x"
    )
