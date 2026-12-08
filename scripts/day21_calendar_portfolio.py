"""Issue monthly product revenue forecasts using 21 closed days of sales."""

import argparse

import numpy as np
import pandas as pd


def predict(sales, baseline, month, complete_through, product_weekdays=False):
    start = pd.Period(month, freq="M").start_time
    cutoff = start + pd.Timedelta(days=20)
    if pd.Timestamp(complete_through) < cutoff:
        raise ValueError("Sales must be complete through day 21")
    base = baseline.loc[baseline.month.eq(month)].set_index("product").forecast_units
    if base.empty or base.index.has_duplicates or base.isna().any() or (base < 0).any():
        raise ValueError("Expected one nonnegative month-start forecast per product")
    history = sales.loc[(sales.sale_date <= cutoff) & sales.product_id.isin(base.index)]
    if history.empty or history.sale_date.min() > cutoff - pd.Timedelta(days=83):
        raise ValueError("Expected at least 84 days of sales history")
    daily = history.pivot_table(index="sale_date", columns="product_id",
                                values="revenue", aggfunc="sum", fill_value=0)
    dates = pd.date_range(history.sale_date.min(), cutoff)
    daily = daily.reindex(index=dates, columns=base.index, fill_value=0)
    prior = daily.loc[start - pd.DateOffset(years=1):start - pd.Timedelta(days=1)]
    total = prior.sum()
    tail = prior.loc[prior.index.day > 21].sum()
    pooled = tail.sum() / total.sum() if total.sum() else 0.25
    planned = base * (tail + 2000 * pooled) / (total + 2000)
    observed = daily.loc[start:].sum()
    previous = prior.loc[prior.index.to_period("M") == start.to_period("M") - 12]
    trading = previous.index[previous.sum(axis=1) > 0]
    end = start + pd.offsets.MonthEnd(0)
    if len(trading) >= 10 and trading[-1].days_in_month - trading[-1].day >= 5:
        end = end.replace(day=trading[-1].day)
    future = pd.date_range(cutoff + pd.Timedelta(days=1), end)
    recent = daily.tail(84)
    rates = recent.groupby(recent.index.dayofweek).mean()
    expected = rates.loc[future.dayofweek].sum()
    exposure = 3 * rates.sum().sum() + expected.sum()
    budget = base.sum() * expected.sum() / exposure if exposure else 0
    sources = (planned, observed, expected) if product_weekdays else (planned, observed)
    signals = [s / s.sum() for s in sources if s.sum() > 0]
    remaining = np.rint(budget * sum(signals) / len(signals)) if signals else base * 0
    result = np.rint(observed * 10000).astype("int64") + remaining.astype("int64")
    return result.rename("forecast_units").reset_index().assign(month=month)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("sales", "baseline", "month", "complete_through", "output"):
        parser.add_argument(field)
    parser.add_argument("--product-weekdays", action="store_true", help="Use experimental weekday allocation")
    args = parser.parse_args()
    sales = pd.read_csv(args.sales, usecols=["sale_date", "product_id", "revenue"],
                        parse_dates=["sale_date"], dtype={"product_id": str})
    baseline = pd.read_csv(args.baseline, dtype={"product": str})
    predict(sales, baseline, args.month, args.complete_through, args.product_weekdays).to_csv(
        args.output, index=False, mode="x")
