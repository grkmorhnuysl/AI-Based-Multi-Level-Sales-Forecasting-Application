"""Transfer basket-conditioned repeat-buyer demand into the day-seven forecast."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from verify_day_seven_target import read_panel


def basket_delta(transactions, month, products):
    cutoff = month.start_time + pd.Timedelta(days=7)
    published = transactions.loc[transactions.sale_date.lt(cutoff)]
    timely = published.loc[published.sale_date.ge((month - 12).start_time)].copy()
    timely["month"] = timely.sale_date.dt.to_period("M")
    timely["early"] = timely.sale_date.dt.day.le(7)
    timely = timely.groupby(["customer_id", "month", "early", "product_id"]).revenue.sum()
    output = pd.Series(0.0, index=products)
    for _, history in timely.groupby(level="customer_id", sort=False):
        buyer = history.droplevel("customer_id")
        if (month, True) not in buyer.index.droplevel("product_id"):
            continue
        current = frozenset(buyer.loc[month, True].index)
        samples = []
        for previous in buyer.index.get_level_values("month").unique():
            if previous >= month or (previous, True) not in buyer.index.droplevel("product_id"):
                continue
            basket = frozenset(buyer.loc[previous, True].index)
            similarity = len(basket & current) / len(basket | current)
            later = buyer.loc[previous, False] if (previous, False) in buyer.index.droplevel("product_id") else pd.Series(dtype=float)
            samples.append((np.exp2(-(month.ordinal - previous.ordinal) / 4), similarity, later))
        if len(samples) < 2:
            continue
        recency = np.array([weight for weight, _, _ in samples])
        similarity = np.array([score for _, score, _ in samples])
        weight = recency / recency.sum()
        conditioned = recency * (0.15 + similarity)
        increment = conditioned / conditioned.sum() - weight
        demand = pd.concat([later for _, _, later in samples], axis=1).fillna(0)
        change = pd.Series(demand.to_numpy() @ increment, index=demand.index)
        matched = change.index.intersection(output.index)
        output.loc[matched] += change.loc[matched]
    return output


def run(source, sales_path, output):
    panel = read_panel(source, "pooled")
    sales = pd.read_csv(
        sales_path,
        usecols=["sale_date", "product_id", "customer_id", "revenue"],
        dtype={"product_id": str, "customer_id": str},
        parse_dates=["sale_date"],
    ).dropna(subset=["customer_id"])
    options = [(0, 0.0)] + [(count, gain) for count in (100, 481, 2403) for gain in (0.25, 0.5, 1.0)]
    losses = dict.fromkeys(options, 0.0)
    for name, rows in panel.groupby("month", sort=True):
        signal = basket_delta(sales, pd.Period(name), rows["product"].to_numpy())
        base = rows.pooled - rows.observed
        rank = base.rank(method="first", ascending=False)
        change = rows["product"].map(signal)
        choice = min(options, key=losses.__getitem__)
        for option in options:
            count, gain = option
            proposed = (base + change.where(rank.le(count), 0) * gain).clip(lower=0)
            value = rows.observed + proposed * base.sum() / proposed.sum()
            losses[option] += (value - rows.actual).abs().sum()
            if option == choice:
                panel.loc[rows.index, "forecast"] = value
        print(name, choice, flush=True)
    panel.to_csv(output, index=False, mode="x")
    print({str(option): 100 * loss / panel.actual.sum() for option, loss in losses.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("source", "sales_path", "output"):
        parser.add_argument(argument, type=Path)
    run(**vars(parser.parse_args()))
