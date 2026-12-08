"""Compare product and catalog-peer year-over-year growth at day seven."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from catalog_peer_day_seven import peer_graph
from product_month_start_revenue import load_sales
from verify_day_seven_target import read_panel


def run(source, sales_path, output):
    panel = read_panel(source, "pooled")
    products = panel["product"].unique()
    dates = pd.date_range("2009-12-01", "2011-11-30")
    sales = load_sales(sales_path, products, dates)
    catalog = pd.read_csv(
        sales_path,
        usecols=["sale_date", "product_id", "description"],
        dtype={"product_id": str},
    )
    catalog = catalog.loc[catalog.product_id.isin(products)].sort_values("sale_date", kind="stable")
    methods = [(kind, count, gain) for kind in ("own", "peers", "shrunk")
               for count in (100, 481, len(products)) for gain in (0.25, 0.5)]
    methods.insert(0, ("base", 0, 0))
    errors = dict.fromkeys(methods, 0.0)
    for month, rows in panel.groupby("month", sort=True):
        np.testing.assert_array_equal(rows["product"], products)
        start = pd.Timestamp(month)
        last_year = start - pd.DateOffset(years=1)
        cutoff = dates.get_loc(start) + 7
        prior_cutoff = dates.get_loc(last_year) + 7
        end = cutoff + start.days_in_month - 7
        prior_end = prior_cutoff + last_year.days_in_month - 7
        cash = sales["revenue"]
        np.testing.assert_allclose(cash[:, cutoff-7:cutoff].sum(axis=1), rows.observed, atol=1e-4)
        np.testing.assert_allclose(cash[:, cutoff-7:end].sum(axis=1), rows.actual, atol=1e-4)
        recent = cash[:, cutoff-56:cutoff].sum(axis=1)
        prior_recent = cash[:, prior_cutoff-56:prior_cutoff].sum(axis=1)
        last_season = cash[:, prior_cutoff:prior_end].sum(axis=1)
        log_growth = np.clip(np.log((recent + 50) / (prior_recent + 50)), -1.1, 1.1)
        peers, weights = peer_graph(catalog, products, str(dates[cutoff].date()))
        peer_growth = (weights * log_growth[peers]).sum(axis=1)
        own_share = prior_recent / (prior_recent + 250)
        growth = {"own": log_growth, "peers": peer_growth,
                  "shrunk": own_share * log_growth + (1 - own_share) * peer_growth}
        base = (rows.pooled - rows.observed).to_numpy()
        rank = pd.Series(base).rank(method="first", ascending=False).to_numpy()
        choice = min(methods, key=errors.__getitem__)
        for method in methods:
            kind, count, gain = method
            if gain:
                candidate = last_season * np.exp(growth[kind])
                # Require enough prior-year activity to apply year-over-year seasonal shape.
                change = np.where((rank <= count) & (prior_recent >= 50), candidate - base, 0)
                remaining = base + gain * change
                remaining *= base.sum() / remaining.sum()
            else:
                remaining = base
            forecast = rows.observed + remaining
            errors[method] += (forecast - rows.actual).abs().sum()
            if method == choice:
                panel.loc[rows.index, "forecast"] = forecast
        print(month, choice)
    panel.to_csv(output, index=False, mode="x")
    for kind in ("base", "own", "peers", "shrunk"):
        method = min((method for method in methods if method[0] == kind), key=errors.__getitem__)
        print(method, 100 * errors[method] / panel.actual.sum())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "sales_path", "output"):
        parser.add_argument(arg, type=Path)
    run(**vars(parser.parse_args()))
