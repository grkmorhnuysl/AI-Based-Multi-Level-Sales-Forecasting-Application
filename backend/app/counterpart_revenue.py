"""Measure independent buyer and item activity signals on frozen revenue cohorts."""

import argparse
import json
from pathlib import Path

import numpy as np

from app.baselines import future_months
from app.invoice_components import indexed_buyer_baskets
from app.model_series import load_snapshot
from app.pooled_features import prepare_pooled_features
from app.product_window_revenue import load_reference, reconcile_monthly_totals
from app.renewal_revenue import historical_scope, load_daily, month_start

SCOPES = ("product", "customer")
SPEND_PRIOR = 500000  # £50 in the canonical 1/10000 GBP units.


def linked_change(links, recent, earlier):
    """Apply counterpart spending changes after removing each focal connection."""
    edges = links.tocoo()
    if edges.nnz == 0:
        return np.ones(links.shape[1])

    def other(matrix):
        total = np.asarray(matrix.sum(axis=1)).ravel()[edges.row]
        own = np.asarray(matrix[edges.row, edges.col]).ravel()
        return np.maximum(0, total - own)

    numerator, denominator = other(recent), other(earlier)
    ratios = np.clip((numerator + SPEND_PRIOR) / (denominator + SPEND_PRIOR), 0.4, 2.5)
    weights = np.sqrt(edges.data)
    change = np.bincount(edges.col, np.log(ratios) * weights, minlength=links.shape[1])
    total = np.bincount(edges.col, weights, minlength=links.shape[1])
    return np.exp(np.divide(change, total, out=np.zeros_like(change), where=total > 0))


class CounterpartAdjustment:
    def __init__(self, history, calendar, positions):
        self.history = history
        self.calendar = calendar
        self.positions = positions

    def __call__(self, panel, start, months, reference):
        cutoff = self.calendar.index(months[0])
        previous_year = self.history[cutoff - 12 : cutoff]
        earlier, recent = sum(previous_year[-6:-3]), sum(previous_year[-3:])
        links = recent + 0.5 * earlier
        annual = sum(previous_year) / 12
        trend = linked_change(links, recent, earlier)[self.positions]
        seasonal = np.vstack(
            [
                linked_change(links, last_year, annual)[self.positions]
                for last_year in previous_year[: len(months)]
            ]
        )

        # Unknown customer IDs still contribute to actual product revenue and the reference.
        linked_total = np.asarray((recent + earlier).sum(axis=0)).ravel()[self.positions]
        begin = (month_start(self.calendar[cutoff - 6]) - start).days
        stop = (month_start(months[0]) - start).days
        observed = panel[:, begin:stop].sum(axis=1)
        share = np.clip(linked_total / np.maximum(observed, 1), 0, 1)
        leads = np.arange(len(months), dtype=float)[:, None]
        trend_scale = trend ** (1 / (1 + leads / 3))
        slope = 1 + share * (trend_scale - 1)
        season = 1 + share * (seasonal - 1)
        return {
            "counterpart_trend": reference * slope,
            "counterpart_trend_preserve_total": reconcile_monthly_totals(
                reference * slope, reference
            ),
            "counterpart_season_preserve_total": reconcile_monthly_totals(
                reference * season, reference
            ),
            "counterpart_combined_preserve_total": reconcile_monthly_totals(
                reference * np.sqrt(slope * season),
                reference,
            ),
        }


def evaluate(snapshot, source, plan, selection_path, control_path):
    fit = plan["development_fit"]
    entities = {
        scope: prepare_pooled_features(snapshot, plan, scope).eligible_entities for scope in SCOPES
    }
    selection, products, actual_selection, reference_selection = load_reference(selection_path)
    control, control_products, actual_control, reference_control = load_reference(control_path)
    months = future_months(fit["end"], 12)
    calendar = (fit["start"], *future_months(fit["start"], 11), *months)
    if (
        calendar[11] != fit["end"]
        or not set(calendar) <= snapshot.complete - snapshot.partial
        or tuple(products) != entities["product"]
        or products != control_products
        or selection != months[:6]
        or control != months[6:]
    ):
        raise ValueError("Expected frozen dates and reference product IDs")
    all_products = sorted(snapshot.series["product"])
    product_positions = {entity: i for i, entity in enumerate(all_products)}
    matrices, buyers = indexed_buyer_baskets(source, all_products, calendar)
    matrices = [matrix[1:] for matrix in matrices]
    histories = {"product": matrices, "customer": [matrix.T.tocsr() for matrix in matrices]}
    positions = {
        "product": [product_positions[entity] for entity in entities["product"]],
        "customer": [buyers[entity] - 1 for entity in entities["customer"]],
    }
    start = month_start(calendar[0])
    end = month_start(future_months(calendar[-1], 1)[0])
    daily = load_daily(source, entities, start, end)
    product_reference = (
        np.vstack((actual_selection, actual_control)),
        np.vstack((reference_selection, reference_control)),
    )
    return {
        "classification": "seen_historical_exploration",
        "scopes": {
            scope: historical_scope(
                daily[scope],
                start,
                scope,
                ids,
                snapshot.series[scope],
                plan,
                product_reference if scope == "product" else None,
                candidate_builder=CounterpartAdjustment(
                    histories[scope], calendar, positions[scope]
                ),
            )
            for scope, ids in entities.items()
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("csv", "profile", "experiment", "selection", "control", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    snapshot = load_snapshot(args.csv, args.profile)
    plan = json.loads(args.experiment.read_text(encoding="utf-8-sig"))
    report = evaluate(snapshot, args.csv, plan, args.selection, args.control)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
