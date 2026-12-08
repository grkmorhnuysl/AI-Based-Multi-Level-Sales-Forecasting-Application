"""Learn whether the first-week share shifts persist within stock-code families."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from day_seven_stock_families import family_sum, group_products
from product_month_start_revenue import load_sales
from verify_day_seven_target import KEYS, read_panel


def family_share(values, family):
    total = family_sum(family, values)
    return np.divide(values, total, out=np.zeros_like(values), where=total > 0)


def persistent_share(cash, family, cutoff, start, horizon):
    def differences(point, left, right):
        normal = cash[:, point - 63:point - 7].sum(axis=1)
        regular_share = family_share(normal, family)
        sales = cash[:, point + left:point + right].sum(axis=1)
        total = family_sum(family, sales)
        shrunk = (sales + 50 * regular_share) / (total + 50)
        return shrunk - regular_share, total

    cross = np.zeros(cash.shape[0])
    squared = np.zeros_like(cross)
    for historic in range(cutoff - 7, 62, -7):
        if historic + horizon > start:
            continue
        recent, _ = differences(historic, -7, 0)
        actual, total = differences(historic, 0, horizon)
        weight = np.exp2(-(cutoff - historic) / 120) * total / (total + 100)
        cross += weight * recent * actual
        squared += weight * recent**2
    slope = ((family_sum(family, cross) + 0.2) /
             (family_sum(family, squared) + 1)).clip(-1, 1)
    early, _ = differences(cutoff, -7, 0)
    return early, slope


def run(source, selection, sales, output):
    control = read_panel(source, "forecast").rename(columns={"forecast": "anchor"})
    split = control.month.min()
    archive = pd.read_csv(selection, dtype={"product": str}, usecols=KEYS + ["observed", "actual", "d4_q0_alloc"])
    archive = archive.loc[archive.month.lt(split)].rename(columns={"d4_q0_alloc": "anchor"})
    panel = pd.concat([archive, control], ignore_index=True).sort_values(KEYS)
    products = control["product"].unique()
    family, variants = group_products(products)
    dates = pd.date_range("2009-12-01", pd.Period(control.month.max()).end_time.normalize())
    cash = load_sales(sales, products, dates)["revenue"]
    options = [("base", 0)] + [(kind, gain) for kind in ("generic", "learned") for gain in (0.25, 0.5, 1)]
    errors = dict.fromkeys(options, 0.0)
    locked = None
    for month, rows in panel.groupby("month", sort=True):
        if month == split:
            locked = min(options, key=errors.get)
            print("Chosen on earlier months:", locked, "products in shared families:", variants.sum())
            errors = dict.fromkeys(options, 0.0)
        np.testing.assert_array_equal(rows["product"], products)
        date = pd.Timestamp(month)
        start = dates.get_loc(date)
        cutoff = start + 7
        horizon = date.days_in_month - 7
        np.testing.assert_allclose(cash[:, start:cutoff].sum(axis=1), rows.observed, atol=1e-4)
        np.testing.assert_allclose(cash[:, start:cutoff + horizon].sum(axis=1), rows.actual, atol=1e-4)
        early, learned = persistent_share(cash, family, cutoff, start, horizon)
        base = (rows.anchor - rows.observed).to_numpy()
        family_total = family_sum(family, base)
        for option in options:
            kind, gain = option
            slope = learned if kind == "learned" else 0.2
            adjusted = np.maximum(0, base + np.where(variants, family_total * early * gain * slope, 0))
            with_shift = family_sum(family, adjusted)
            adjusted *= np.divide(family_total, with_shift, out=np.ones_like(family_total), where=with_shift > 0)
            forecast = rows.observed + adjusted
            errors[option] += (forecast - rows.actual).abs().sum()
            if option == locked:
                panel.loc[rows.index, "forecast"] = forecast
    result = panel.loc[panel.month.ge(split)]
    print({str(option): 100 * error / result.actual.sum() for option, error in errors.items()})
    result.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "selection", "sales", "output"):
        parser.add_argument(arg, type=Path)
    run(**vars(parser.parse_args()))
