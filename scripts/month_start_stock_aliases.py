"""Test product-share shifts between historical stock codes with the same description."""

import argparse
from pathlib import Path

import pandas as pd
from month_start_calibration import KEYS, score
from month_start_product_mix import SELECTION_END


def snapshot(sales, issue, panel):
    past = sales.loc[sales.sale_date.lt(issue)]
    descriptions = (
        past.loc[past.description.notna(), ["product", "description"]]
        .drop_duplicates("product", keep="last")
        .set_index("product")
        .description
    )
    labels = descriptions.str.upper().str.replace(r"\s+", " ", regex=True).str.strip()
    known = panel.set_index("product").join(labels.rename("label"))
    known = known.loc[known.label.str.len().ge(6)].copy()
    known = known.loc[known.label.duplicated(keep=False)]
    if known.empty:
        return pd.DataFrame(columns=["revenue", "quantity"]), 0
    live = past.loc[
        past["product"].isin(known.index) & past.sale_date.ge(issue - pd.Timedelta(days=84))
    ].copy()
    live["recent"] = live.sale_date.ge(issue - pd.Timedelta(days=28))
    stats = (
        live.groupby(["product", "recent"])
        .agg(
            revenue=("revenue", "sum"), quantity=("quantity", "sum"), days=("sale_date", "nunique")
        )
        .reindex(
            pd.MultiIndex.from_product([known.index, [False, True]], names=["product", "recent"]),
            fill_value=0,
        )
    )
    recent = stats.xs(True, level="recent").reindex(known.index, fill_value=0)
    earlier = stats.xs(False, level="recent").reindex(known.index, fill_value=0)
    recent_total = recent.groupby(known.label).transform("sum")
    earlier_total = earlier.groupby(known.label).transform("sum")
    recent_shares = recent / recent_total.where(recent_total.gt(0))
    change = recent_shares - earlier / earlier_total.where(earlier_total.gt(0))
    mover = recent.days.ge(3) & change.revenue.ge(0.15) & change.quantity.ge(0.15)
    eligible = mover.groupby(known.label).transform("any")
    chosen = known.loc[eligible]
    budget = chosen.hurdle_units.groupby(chosen.label).transform("sum")
    updates = recent_shares.loc[chosen.index, ["revenue", "quantity"]].mul(budget, axis="index")
    return updates, chosen.label.nunique()


def evaluate(source, sales, output):
    panel = pd.read_csv(source, dtype={"product": str}).sort_values(KEYS, ignore_index=True)
    if panel.empty or panel.duplicated(KEYS).any():
        raise ValueError("Expected unique product-month rows")
    fields = ["sale_date", "product_id", "description", "revenue", "quantity"]
    sales = pd.read_csv(
        sales, dtype={"product_id": str}, usecols=fields, parse_dates=["sale_date"]
    ).rename(columns={"product_id": "product"})
    sales = sales.loc[sales["product"].isin(panel["product"])].sort_values(
        "sale_date", kind="stable"
    )
    anchor = panel.hurdle_units
    affected = pd.Series(False, index=panel.index)
    for name in ("revenue", "quantity"):
        panel[name] = anchor
    for month, group in panel.groupby("month", sort=True):
        proposed, groups = snapshot(sales, pd.Timestamp(month), group)
        matched = group.set_index("product").index.isin(proposed.index)
        affected.loc[group.index[matched]] = True
        panel.loc[group.index[matched], proposed.columns] = proposed.reindex(
            group.loc[matched, "product"]
        ).to_numpy()
        print(f"{month} affected groups {groups}, products {int(matched.sum())}")
    selection = panel.month.le(SELECTION_END)
    early = panel.loc[selection]
    reference = (early.hurdle_units - early.actual_units).abs()
    winner, best, chosen = anchor, 0, None
    for method in ("revenue", "quantity"):
        for weight in (0.25, 0.5):
            candidate = anchor + weight * (panel[method] - anchor)
            gains = reference - (candidate.loc[selection] - early.actual_units).abs()
            monthly = gains.groupby(early.month).sum()
            robust = gains.sum() > max(0, monthly.max())
            wape, _ = score(early.actual_units, candidate.loc[selection])
            print(f"selection {method}/{weight}: WAPE {wape:.4f}, robust {robust}")
            if robust and gains.sum() > best:
                winner, best, chosen = candidate, gains.sum(), (method, weight)
    print(f"Selected on earlier months: {chosen}")
    for name, forecast in (("reference", anchor), ("selected", winner)):
        wape, bias = score(panel.loc[~selection, "actual_units"], forecast.loc[~selection])
        print(f"historical {name}: WAPE {wape:.4f}, bias {bias:+.4f}")
    control_affected = affected & ~selection
    controllable_error = (anchor - panel.actual_units).loc[control_affected].abs().sum()
    most_saved = 100 * controllable_error / panel.loc[~selection, "actual_units"].sum()
    print(f"Hindsight upper bound on gain for the affected rows: {most_saved:.4f} WAPE points")
    panel["alias_units"] = winner
    panel[[*KEYS, "actual_units", "hurdle_units", "alias_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
