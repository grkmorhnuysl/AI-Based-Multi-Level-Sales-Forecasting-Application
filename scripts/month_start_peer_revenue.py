"""Forecast monthly product revenue using variants and related catalog products."""

import re
from dataclasses import dataclass
from datetime import timedelta
from functools import partial
from pathlib import Path

import numpy as np
from app.catalog_revenue import catalog_neighbors
from app.product_window_revenue import (
    WINDOW_DAYS,
    experiment_parser,
    month_start,
    next_month,
    run,
)
from catboost import CatBoostRegressor
from day_seven_stock_movements import extract, features, recovery_features
from scipy.sparse import coo_matrix

MIN_HISTORY = 196


def variant_neighbors(products):
    families = [re.sub(r"(?<=\d)[A-Za-z]+$", "", product) for product in products]
    _, inverse, counts = np.unique(families, return_inverse=True, return_counts=True)
    rows, columns = [], []
    for index, count in enumerate(counts):
        if count > 1:
            items = np.flatnonzero(inverse == index)
            rows.extend(np.repeat(items, count))
            columns.extend(np.tile(items, count))
    graph = coo_matrix((np.ones(len(rows)), (rows, columns)), shape=(len(families), len(families)))
    graph = graph.tocsr()
    graph.setdiag(0)
    graph.eliminate_zeros()
    return graph


@dataclass(frozen=True)
class TrainingWindow:
    end: int
    core: np.ndarray
    peer: np.ndarray
    scale: np.ndarray
    target: np.ndarray


class CatalogWindows:
    def __init__(self, windows, stock, graphs):
        self.windows = windows
        self.stock = stock
        self.graphs = graphs
        self.units = np.diff(windows.totals[1], axis=1)

    def frame(self, start, end):
        windows = self.windows
        common, seasonal, scale, _ = windows.features(start, end)
        revenue, _, invoice_count, _ = windows.totals
        weeks = np.diff(revenue[:, start - 7 * np.arange(12, -1, -1)], axis=1)
        sales = windows.revenue[:, start - 84 : start]
        last_sale = np.max(np.where(sales > 0, np.arange(start - 84, start), start - 85), axis=1)
        past = start - np.array([7, 14, 28, 56, 84, 168])
        recent = revenue[:, start, None] - revenue[:, past]
        invoices = invoice_count[:, start, None] - invoice_count[:, past]
        core = [
            common,
            seasonal,
            np.log1p(start - last_sale),
            np.log1p(np.std(weeks, axis=1) / scale),
            np.log1p(recent / np.maximum(invoices, 1) / 10000),
            np.log1p(weeks / scale[:, None]),
            np.log1p((weeks > 0).sum(axis=1)),
            features(self.stock, start),
            recovery_features(self.stock, self.units, start),
        ]
        peer = []
        for graph in self.graphs:
            peer_scale = graph @ scale
            peer_revenue = graph @ recent
            peer.extend(
                (
                    np.log1p(peer_revenue / np.maximum(1, peer_scale[:, None])),
                    recent / np.maximum(1, recent + peer_revenue),
                    np.log1p(peer_scale / 10000),
                )
            )
        for days in (28, 56, 84):
            latest = windows.actual(start - days, start)
            previous = windows.actual(start - 2 * days, start - days)
            peer.append(np.log((latest + 0.25 * scale) / (previous + 0.25 * scale)))
        for offset in (-14, 0, 14):
            last_year = start - 364 + offset
            if last_year < 0:
                peer.extend([np.full(len(scale), np.nan)] * (1 + len(self.graphs)))
            else:
                prior = windows.actual(last_year, last_year + end - start)
                peer.append(np.log1p(prior / scale))
                for graph in self.graphs:
                    peer.append(np.log1p((graph @ prior) / np.maximum(1, graph @ scale)))
        return (
            np.column_stack(core).astype(np.float32),
            np.column_stack(peer).astype(np.float32),
            scale,
        )


def forecast_model(history, core, peer, scale, start, duration):
    fit = np.column_stack(
        (np.vstack([row.core for row in history]), np.vstack([row.peer for row in history]))
    )
    y = np.concatenate([row.target for row in history])
    weights = np.concatenate([row.scale for row in history]) / 10000
    age = np.repeat([start - row.end for row in history], len(scale))
    model = CatBoostRegressor(
        loss_function="RMSE",
        iterations=180,
        depth=5,
        learning_rate=0.075,
        random_seed=42,
        thread_count=4,
        allow_writing_files=False,
        verbose=False,
    )
    model.fit(fit, np.sqrt(y), sample_weight=np.sqrt(weights) * np.exp2(-age / 140))
    pred = np.maximum(0, model.predict(np.column_stack((core, peer)))) ** 2
    return pred * scale * duration / WINDOW_DAYS


def peer_forecasts(windows, months, products, *, source, archive):
    earliest = windows.start + timedelta(days=MIN_HISTORY)
    last_day_before_catalog_freeze = earliest.replace(day=1) - timedelta(days=1)
    catalog_month = last_day_before_catalog_freeze.strftime("%Y-%m")
    graphs = (catalog_neighbors(source, products, catalog_month), variant_neighbors(products))
    dates = [
        (windows.start + timedelta(days=offset)).isoformat()
        for offset in range(windows.revenue.shape[1])
    ]
    catalog = CatalogWindows(windows, extract(archive, products, dates), graphs)

    last = (month_start(months[-1]) - windows.start).days
    training = {(t, t + WINDOW_DAYS) for t in range(MIN_HISTORY, last - WINDOW_DAYS + 1, 7)}
    first_month = next_month(earliest.strftime("%Y-%m")) if earliest.day > 1 else earliest
    while first_month < month_start(months[-1]):
        start = (first_month - windows.start).days
        first_month = next_month(first_month.strftime("%Y-%m"))
        training.add((start, (first_month - windows.start).days))

    samples = []
    for start, end in sorted(training, key=lambda bounds: bounds[1]):
        core, peer, scale = catalog.frame(start, end)
        actual = windows.actual(start, end) / scale * WINDOW_DAYS / (end - start)
        samples.append(TrainingWindow(end, core, peer, scale, actual))

    forecasts = {}
    for month in months:
        start = (month_start(month) - windows.start).days
        end = (next_month(month) - windows.start).days
        closed = [sample for sample in samples if sample.end <= start]
        if not closed:
            raise ValueError(f"No eligible training windows have closed by the start of {month}")
        core, peer, scale = catalog.frame(start, end)
        forecasts[month] = {
            "catboost_peer_sqrt": forecast_model(closed, core, peer, scale, start, end - start)
        }
        print(month, "closed windows", len(closed), flush=True)
    return forecasts


if __name__ == "__main__":
    parser = experiment_parser(__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    run(args, generate=partial(peer_forecasts, source=args.csv, archive=args.archive))
