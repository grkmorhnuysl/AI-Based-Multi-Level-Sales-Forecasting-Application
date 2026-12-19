"""Backtest customer-level repeat visits with a beta-geometric Poisson model."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from month_start_calibration import KEYS, score
from month_start_product_mix import SELECTION_END
from scipy.optimize import minimize
from scipy.special import betaincinv, betaln, expit, gammaln


def customer_history(visits, issue):
    known = visits.loc[visits.sale_date.lt(issue)]
    grouped = known.groupby("customer_id").sale_date.agg(["size", "min", "max"])
    grouped["x"] = grouped["size"] - 1
    grouped["recency"] = (grouped["max"] - grouped["min"]).dt.days
    grouped["tenure"] = (issue - grouped["min"]).dt.days
    return grouped[["x", "recency", "tenure"]]


def rates(history, horizon):
    x, recency, tenure = history[["x", "recency", "tenure"]].to_numpy().T
    repeated = x > 0

    def dead_alive_ratio(r, alpha, a, b):
        odds = np.full(len(x), -np.inf)
        odds[repeated] = np.log(a / (b + x[repeated] - 1)) + (r + x[repeated]) * np.log(
            (alpha + tenure[repeated]) / (alpha + recency[repeated])
        )
        return odds

    start = np.log([0.8, 50, 1.0, 3.0])

    def objective(parameters):
        r, alpha, a, b = np.exp(parameters)
        alive = (
            gammaln(r + x)
            - gammaln(r)
            + r * np.log(alpha)
            - (r + x) * np.log(alpha + tenure)
            + betaln(a, b + x)
            - betaln(a, b)
        )
        likelihood = alive + np.logaddexp(0, dead_alive_ratio(r, alpha, a, b))
        return -likelihood.mean() + 0.0001 * np.sum((parameters - start) ** 2)

    result = minimize(
        objective,
        start,
        method="L-BFGS-B",
        bounds=np.log(np.array([[0.03, 15], [1, 500], [0.02, 15], [0.05, 60]])),
    )
    if not result.success:
        raise ValueError(f"Customer visit model failed to fit: {result.message}")
    r, alpha, a, b = np.exp(result.x)
    active = expit(-dead_alive_ratio(r, alpha, a, b))
    q = betaincinv(a, b + x[:, None], (np.arange(8) + 0.5) / 8)
    q = np.maximum(q, 1e-9)
    integral = (
        -np.expm1(-(r + x[:, None]) * np.log1p(q * horizon / (alpha + tenure[:, None])))
        / q
    )
    adjusted = active * integral.mean(axis=1)
    continuing = (r + x) * horizon / (alpha + tenure)
    return pd.DataFrame(
        {"expected": adjusted, "continuing": continuing}, index=history.index
    )


def estimate(sales, visits, issue, products):
    history = customer_history(visits, issue)
    monthly = rates(history, issue.days_in_month)
    start = issue - pd.Timedelta(days=84)
    eligible = monthly.loc[history.x.ge(1)]
    visit_counts = (
        visits.loc[visits.sale_date.between(start, issue, inclusive="left")]
        .groupby("customer_id")
        .size()
    )
    eligible = eligible.join(visit_counts.rename("recent_visits"), how="inner")
    amount = sales.loc[sales.sale_date.between(start, issue, inclusive="left")]
    baskets = (
        amount.loc[amount.product_id.isin(products)]
        .groupby(["customer_id", "product_id"], as_index=False)
        .revenue.sum()
        .merge(
            eligible, left_on="customer_id", right_index=True, validate="many_to_one"
        )
    )
    money = baskets.revenue / baskets.recent_visits
    observed = baskets.recent_visits * issue.days_in_month / 84
    by_product = (
        baskets.assign(
            empirical=money * (baskets.expected - observed),
            dropout=money * (baskets.expected - baskets.continuing),
        )
        .groupby("product_id")[["empirical", "dropout"]]
        .sum()
    )
    return by_product.reindex(products, fill_value=0), eligible, baskets


def evaluate(source, sales, output):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        KEYS, ignore_index=True
    )
    if rows.empty or rows.duplicated(KEYS).any():
        raise ValueError("Expected distinct product-month rows")
    fields = ["sale_date", "customer_id", "product_id", "revenue"]
    lines = pd.read_csv(
        sales,
        usecols=fields,
        dtype={"customer_id": str, "product_id": str},
        parse_dates=["sale_date"],
    ).dropna(subset=["customer_id"])
    visits = lines[["sale_date", "customer_id"]].drop_duplicates()
    products = rows["product"].unique()
    candidates = {"reference": rows.hurdle_units.copy()}
    counts = {}
    hindsight = rows.hurdle_units.copy()
    errors = []
    for month, group in rows.groupby("month"):
        np.testing.assert_array_equal(group["product"], products)
        issue = pd.Timestamp(month)
        signals, eligible, baskets = estimate(lines, visits, issue, products)
        limited, prefix_eligible, prefix_baskets = estimate(
            lines.loc[lines.sale_date.lt(issue)],
            visits.loc[visits.sale_date.lt(issue)],
            issue,
            products,
        )
        pd.testing.assert_frame_equal(signals, limited)
        pd.testing.assert_frame_equal(eligible, prefix_eligible)
        pd.testing.assert_frame_equal(baskets, prefix_baskets)
        counts[month] = len(eligible)
        reference = group.hurdle_units.to_numpy()
        # Realized visits are used only for the retrospective diagnostic.
        end = issue + pd.offsets.MonthBegin(1)
        actual = visits.loc[visits.sale_date.between(issue, end, inclusive="left")]
        realized = (
            actual.groupby("customer_id").size().reindex(eligible.index, fill_value=0)
        )
        empirical = eligible.recent_visits * issue.days_in_month / 84
        errors.append(
            {
                "month": month,
                "baseline": (realized - empirical).abs().sum(),
                "modeled": (realized - eligible.expected).abs().sum(),
                "actual": realized.sum(),
            }
        )
        basket_diff = baskets.customer_id.map(realized) - baskets.customer_id.map(
            empirical
        )
        basket_value = baskets.revenue / baskets.recent_visits
        movement = (basket_diff * basket_value).groupby(baskets.product_id).sum()
        oracle = np.maximum(
            0, reference + movement.reindex(products, fill_value=0).to_numpy() * 10_000
        )
        hindsight.loc[group.index] = oracle * reference.sum() / oracle.sum()
        rank = group.hurdle_units.rank(method="first", ascending=False).to_numpy()
        for kind in ("empirical", "dropout"):
            for limit in (481, len(products)):
                delta = np.where(rank <= limit, 10_000 * signals[kind], 0)
                for gain in (0.25, 0.5):
                    estimate_units = np.maximum(0, reference + gain * delta)
                    estimate_units *= reference.sum() / estimate_units.sum()
                    key = (kind, limit, gain)
                    if key not in candidates:
                        candidates[key] = rows.hurdle_units.copy()
                    candidates[key].loc[group.index] = estimate_units
    selection = rows.loc[rows.month.le(SELECTION_END)]
    reference_error = (selection.actual_units - selection.hurdle_units).abs()
    winner, best = "reference", 0.0
    for key, values in candidates.items():
        forecast = values.loc[selection.index]
        gain = reference_error - (selection.actual_units - forecast).abs()
        stable = gain.sum() > max(0, gain.groupby(selection.month).sum().max())
        wape, bias = score(selection.actual_units, forecast)
        print(f"selection {key}: WAPE {wape:.4f}, bias {bias:+.4f}, stable={stable}")
        if stable and gain.sum() > best:
            winner, best = key, gain.sum()
    historical = rows.loc[rows.month.gt(SELECTION_END)]
    for key in dict.fromkeys(("reference", winner)):
        wape, bias = score(
            historical.actual_units, candidates[key].loc[historical.index]
        )
        print(f"historical {key}: WAPE {wape:.4f}, bias {bias:+.4f}")
    visits_error = pd.DataFrame(errors).set_index("month")
    if not np.isfinite(hindsight).all():
        raise ValueError("Expected finite diagnostic revenue for every product-month")
    np.testing.assert_allclose(
        hindsight.groupby(rows.month).sum(), rows.hurdle_units.groupby(rows.month).sum()
    )
    for phase, panel in (("selection", selection), ("historical", historical)):
        error = visits_error.loc[panel.month.unique()].sum()
        wape, bias = score(panel.actual_units, hindsight.loc[panel.index])
        print(
            f"{phase} repeat-visit WAPE {100 * error.baseline / error.actual:.4f} "
            f"-> {100 * error.modeled / error.actual:.4f}; "
            f"hindsight product WAPE {wape:.4f}, bias {bias:+.4f}"
        )
    print(f"Eligible buyers: {counts}")
    rows["candidate_units"] = candidates[winner]
    np.testing.assert_allclose(
        rows.candidate_units.groupby(rows.month).sum(),
        rows.hurdle_units.groupby(rows.month).sum(),
    )
    rows[[*KEYS, "actual_units", "hurdle_units", "candidate_units"]].to_csv(
        output, index=False, mode="x"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "sales", "output"):
        parser.add_argument(field, type=Path)
    evaluate(**vars(parser.parse_args()))
