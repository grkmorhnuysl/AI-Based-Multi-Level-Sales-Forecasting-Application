"""Test whether post-adjustment recovery improves a day-zero stock movement model."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from day_seven_stock_movements import extract, recovery_features
from month_start_calibration import KEYS, score
from month_start_pooled_mix import load_series
from month_start_product_mix import SELECTION_END
from month_start_returns_mix import blend, predict, stock_fields

FIRST_ORIGIN = 196


def evaluate(source, sales, archive, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        KEYS, ignore_index=True
    )
    if rows.empty or rows.duplicated(KEYS).any():
        raise ValueError("Expected unique product-month rows")
    products = rows["product"].unique()
    dates, arrays = load_series(sales, products, enriched=False)
    raw = extract(archive, products, dates.strftime("%Y-%m-%d"))
    units = np.diff(arrays[1], axis=1)
    aggregated = [
        np.pad(array.cumsum(axis=1), ((0, 0), (1, 0)))
        for array in np.moveaxis(raw, -1, 0)
    ]

    def recovery(_events, day, _scale):
        return recovery_features(raw, units, day).astype(np.float32)

    rows["spike"] = False
    for month, group in rows.groupby("month"):
        np.testing.assert_array_equal(group["product"], products)
        issue = pd.Timestamp(month)
        cut = dates.get_loc(issue)
        expected = arrays[0][:, cut + issue.days_in_month] - arrays[0][:, cut]
        np.testing.assert_allclose(
            group.actual_units, expected * 10_000, atol=0.01, rtol=0
        )
        np.testing.assert_array_equal(
            recovery(None, cut, None),
            recovery_features(raw[:, :cut], units[:, :cut], cut).astype(np.float32),
        )
        scale = np.maximum(10, (arrays[0][:, cut] - arrays[0][:, cut - 84]) / 3)
        rows.loc[group.index, "spike"] = expected >= np.maximum(
            250, 1.5 * scale * issue.days_in_month / 28
        )

    rows["candidate_units"] = rows.hurdle_units
    rows = predict(
        rows,
        dates,
        arrays,
        aggregated,
        recovery,
        baseline_features=stock_fields,
        first_origin=FIRST_ORIGIN,
    )
    selection = rows.month.le(SELECTION_END)
    early = rows.loc[selection]
    loss = (early.hurdle_units - early.actual_units).abs()
    winner, best_gain, chosen = rows.hurdle_units, 0, "reference"
    for active in (True, False):
        for gain in (0.25, 0.5):
            forecast = blend(rows, active, gain)
            saved = loss - (forecast.loc[selection] - early.actual_units).abs()
            robust = saved.sum() > max(0, saved.groupby(early.month).sum().max())
            wape, bias = score(early.actual_units, forecast.loc[selection])
            print(
                f"selection {active}/{gain}: WAPE {wape:.4f}, bias {bias:+.4f}, stable={robust}"
            )
            if robust and saved.sum() > best_gain:
                winner, best_gain, chosen = forecast, saved.sum(), (active, gain)
    for phase, group in (("selection", early), ("historical", rows.loc[~selection])):
        original, _ = score(group.actual_units, group.hurdle_units)
        wape, bias = score(group.actual_units, winner.loc[group.index])
        spike = group.spike.astype(bool)
        covered = group.event_active & spike
        error = (group.actual_units - group.hurdle_units).abs()
        print(
            f"{phase} {chosen}: WAPE {original:.4f} -> {wape:.4f}, bias {bias:+.4f}; "
            f"active {group.event_active.sum()}, spikes covered {covered.sum()}/{spike.sum()}, "
            f"covered spike error {error[covered].sum() / error.sum():.2%}"
        )
    np.testing.assert_allclose(
        winner.groupby(rows.month).sum(), rows.hurdle_units.groupby(rows.month).sum()
    )
    rows["candidate_units"] = winner
    rows[
        [
            *KEYS,
            "actual_units",
            "hurdle_units",
            "candidate_units",
            "event_active",
            "spike",
        ]
    ].to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "archive", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
