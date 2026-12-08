"""Evaluate a fixed midpoint of the two day-21 product forecasts in a backtest CSV."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path


def midpoint(local, calibrated):
    # Both inputs include the same realized sales through day 21.
    return (local + calibrated + 1) // 2


def evaluate(path):
    totals = defaultdict(lambda: [0] * 8)
    with path.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            actual = int(row["actual_units"])
            local = int(row["uncalibrated_update_units"])
            calibrated = int(row["forecast_units"])
            forecasts = (local, calibrated, midpoint(local, calibrated))
            segment = "with_sales" if int(row["observed_units"]) else "without_sales"
            for group in ("all", row["month"], segment):
                values = totals[row["partition"], group]
                values[0] += 1
                values[1] += actual
                for i, prediction in enumerate(forecasts):
                    values[2 + i] += abs(prediction - actual)
                    values[5 + i] += prediction - actual
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backtest", type=Path)
    args = parser.parse_args()
    print("partition group rows WAPE(local/branch/blend) bias(local/branch/blend)")
    for (period, group), (rows, actual, *errors) in sorted(evaluate(args.backtest).items()):
        rates = [f"{100 * error / actual:.3f}" if actual else "n/a" for error in errors]
        print(period, group, rows, *rates)
