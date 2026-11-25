"""Learn direct corrections to the frozen seventh-day monthly forecasts."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from product_month_start_revenue import build_month, load_sales


def evaluate(sales_path, source, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    archive = []
    models = [(2, 0.5), (2, 0), (3, 0.5), (3, 0)]
    predictions = {}
    for month, group in rows.groupby("month"):
        issue = dates.get_loc(pd.Timestamp(month + "-01"))
        features, scale, observed, actual = build_month(sales, dates, issue, 7)
        remaining = group.forecast.to_numpy() - observed
        alternative = group.d4_q0_alloc.to_numpy() - observed
        baseline = (remaining + alternative) / 2
        np.testing.assert_allclose(observed + actual, group.actual, atol=1e-4)
        normalizer = baseline + scale + 5
        features = np.column_stack(
            [
                features,
                baseline / normalizer,
                alternative / normalizer,
                remaining / normalizer,
                observed / normalizer,
            ]
        )
        if len(archive) >= 3:
            x, norm, old_base, old_actual = (
                np.concatenate(part) for part in zip(*archive, strict=True)
            )
            for depth, quantile in models:
                label = (old_actual - old_base) / norm
                params = {
                    "objective": "reg:quantileerror",
                    "quantile_alpha": quantile,
                    "max_depth": depth,
                    "eta": 0.045,
                    "nthread": 4,
                    "seed": 42,
                }
                if not quantile:
                    params.pop("quantile_alpha")
                    params["objective"] = "reg:squarederror"
                    label = np.clip(label, -1, 1.5)
                model = xgb.train(
                    params, xgb.DMatrix(x, label=label, weight=norm, nthread=4), 75
                )
                correction = (
                    model.predict(xgb.DMatrix(features, nthread=4)) * normalizer
                )
                for strength in (0.5, 1):
                    pred = np.maximum(0, baseline + strength * correction)
                    for scale_method in ("raw", "ref"):
                        value = (
                            pred
                            if scale_method == "raw"
                            else pred * remaining.sum() / pred.sum()
                        )
                        name = f"d{depth}_q{quantile}_s{strength}_{scale_method}"
                        predictions.setdefault(name, np.full(len(rows), np.nan))[
                            group.index
                        ] = observed + value
        archive.append((features, normalizer, baseline, actual))
    use = rows.month >= "2011-03"
    actual = rows.actual.to_numpy()
    for name, forecast in {"reference": rows.forecast, **predictions}.items():
        print(
            name,
            *[
                (
                    round(
                        100
                        * abs(forecast[mask] - actual[mask]).sum()
                        / actual[mask].sum(),
                        3,
                    ),
                    round(
                        100
                        * (forecast[mask] - actual[mask]).sum()
                        / actual[mask].sum(),
                        3,
                    ),
                )
                for mask in (use & (rows.month <= "2011-05"), rows.month > "2011-05")
            ],
        )
    pd.concat(
        [rows[["month", "product", "actual", "forecast"]], pd.DataFrame(predictions)],
        axis=1,
    ).to_csv(output, mode="x", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("sales_path", "source", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
