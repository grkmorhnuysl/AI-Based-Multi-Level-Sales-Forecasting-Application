"""Forecast month-start revenue using repeat buyer–product pairs and other sales."""

from collections import deque
from dataclasses import dataclass
from functools import partial

import numpy as np
import pandas as pd
import xgboost as xgb
from app.canonical_csv import money_units
from app.product_window_revenue import experiment_parser, month_start, next_month, run

THREADS = 3


class VisitIndex:
    """Index daily visits by entity and day with prefix sums for half-open windows."""

    def __init__(self, entities, days, revenue, size, stride):
        keys = entities.astype(np.int64) * stride + days
        order = np.argsort(keys)
        self.keys = keys[order]
        self.days = days[order]
        self.prefix = np.concatenate(([0], np.cumsum(revenue[order], dtype=np.int64)))
        self.offsets = np.arange(size, dtype=np.int64) * stride

    def position(self, day):
        return np.searchsorted(self.keys, self.offsets + day)

    def history(self, day, widths):
        end = self.position(day)
        start = np.column_stack([self.position(max(0, day - width)) for width in widths])
        count = end[:, None] - start
        revenue = self.prefix[end, None] - self.prefix[start]
        gap = np.where(count[:, -1] > 0, day - self.days[np.maximum(0, end - 1)], widths[-1])
        return count, revenue, gap

    def value(self, start, end):
        return self.prefix[self.position(end)] - self.prefix[self.position(start)]


@dataclass(frozen=True)
class RepeatSample:
    products: np.ndarray
    features: np.ndarray
    scale: np.ndarray


class BuyerHistory:
    def __init__(self, lines, product_count, day_count):
        self.product_count = product_count
        buyer, buyers = pd.factorize(lines.customer_id)
        pairs, keys = pd.factorize(buyer * product_count + lines.sku.to_numpy())
        self.buyer, self.product = np.divmod(keys, product_count)
        self.pairs = self.index(buyer_pairs=pairs, lines=lines, size=len(keys), days=day_count)
        self.buyers = self.index(buyer_pairs=buyer, lines=lines, size=len(buyers), days=day_count)

    @staticmethod
    def index(buyer_pairs, lines, size, days):
        groups = lines.assign(entity=buyer_pairs).groupby(["entity", "day"], as_index=False)
        daily = groups.revenue.sum()
        return VisitIndex(
            daily.entity.to_numpy(), daily.day.to_numpy(), daily.revenue.to_numpy(), size, days + 1
        )

    def sample(self, cutoff, end, *, seasonal_return=False):
        pair_count, pair_value, gap = self.pairs.history(cutoff, (7, 28, 56, 112, 196))
        account_count, account_value, account_gap = self.buyers.history(cutoff, (14, 56, 196))
        eligible = (pair_count[:, 3] > 0) | (pair_count[:, 4] >= 3)
        if seasonal_return:
            long_count, long_value, long_gap = self.pairs.history(cutoff, (420,))
            season_value = np.zeros(len(eligible), dtype=np.int64)
            if cutoff >= 364:
                season_value = self.pairs.value(max(0, cutoff - 385), end - 343)
            # Include long-gap buyers only when a repeat history supports the same season.
            eligible |= (long_count[:, 0] >= 2) & (season_value > 0)
        indices = np.flatnonzero(eligible)
        buyer = self.buyer[eligible]
        product = self.product[eligible]
        pair_count, pair_value, gap = pair_count[eligible], pair_value[eligible], gap[eligible]
        # Smooth the per-visit denominator so single small orders do not make the target explode.
        scale = np.maximum(10000, (pair_value[:, -1] + 100000) / (pair_count[:, -1] + 1))
        if seasonal_return:
            long_scale = (long_value[eligible, 0] + 100000) / (long_count[eligible, 0] + 1)
            scale = np.where(pair_count[:, -1] > 0, scale, np.maximum(10000, long_scale))
        prior_year = np.zeros(len(indices))
        if cutoff >= 364:
            prior_year = self.pairs.value(cutoff - 364, end - 364)[indices] / scale
        features = np.column_stack(
            (
                np.log1p(pair_count),
                np.log1p(pair_value / scale[:, None]),
                np.log1p(scale / 10000),
                gap,
                gap * pair_count[:, -1] / 196,
                np.log1p(account_count[buyer]),
                np.log1p(account_value[buyer] / 10000),
                account_gap[buyer],
                pair_value[:, -1] / np.maximum(1, account_value[buyer, -1]),
                prior_year,
                np.full(len(indices), end - cutoff),
            )
        )
        available = self.aggregate(product, pair_value[:, -1])
        counts = self.aggregate(product, pair_count[:, 3])
        repeat_signals = np.column_stack((np.log1p(available / 10000), np.log1p(counts)))
        if seasonal_return:
            seasonal_value = season_value[eligible]
            features = np.column_stack(
                (
                    features,
                    np.log1p(long_count[eligible, 0]),
                    np.log1p(long_value[eligible, 0] / scale),
                    long_gap[eligible],
                    np.log1p(seasonal_value / scale),
                )
            )
            repeat_signals = np.column_stack(
                (
                    repeat_signals,
                    np.log1p(self.aggregate(product, seasonal_value) / 10000),
                    np.log1p(self.aggregate(product, pair_count[:, -1] == 0)),
                )
            )
        return indices, repeat_signals, RepeatSample(product, features, scale)

    def aggregate(self, products, values):
        return np.bincount(products, weights=values, minlength=self.product_count)


def load_buyer_history(path, products, windows):
    lines = pd.read_csv(
        path,
        usecols=["product_id", "customer_id", "sale_date", "revenue"],
        dtype={"product_id": str, "customer_id": str, "revenue": str},
    )
    lines["sku"] = lines.product_id.map({product: index for index, product in enumerate(products)})
    lines = lines.dropna(subset=["customer_id", "sku"]).copy()
    lines["day"] = (pd.to_datetime(lines.sale_date) - pd.Timestamp(windows.start)).dt.days
    days = windows.revenue.shape[1]
    columns = ["customer_id", "sku", "day", "revenue"]
    lines = lines.loc[lines.day.ge(0) & lines.day.lt(days), columns]
    lines["sku"] = lines.sku.astype(np.int64)
    lines["revenue"] = lines.revenue.map(money_units)
    return BuyerHistory(lines, len(products), days)


def fit_repeat(history, current):
    features = np.vstack([sample.features for sample, _ in history])
    scale = np.concatenate([sample.scale for sample, _ in history])
    label = np.concatenate([actual for _, actual in history]) / scale
    train = xgb.QuantileDMatrix(
        features, label=label, weight=np.sqrt(scale / 10000), max_bin=96, nthread=THREADS
    )
    model = xgb.train(
        {
            "objective": "reg:tweedie",
            "tweedie_variance_power": 1.5,
            "tree_method": "hist",
            "max_bin": 96,
            "max_depth": 4,
            "eta": 0.065,
            "nthread": THREADS,
            "seed": 42,
        },
        train,
        num_boost_round=100,
    )
    return model.inplace_predict(current.features) * current.scale


def fit_product(history, current, scale):
    features = np.vstack([row[0] for row in history])
    weights = np.concatenate([row[1] for row in history]) / 10000
    labels = np.vstack([row[2] for row in history])
    train = xgb.QuantileDMatrix(features, weight=weights, max_bin=128, nthread=THREADS)
    params = {
        "objective": "reg:squarederror",
        "tree_method": "hist",
        "max_bin": 128,
        "eta": 0.05,
        "max_depth": 3,
        "nthread": THREADS,
        "seed": 42,
    }
    predictions = []
    for label in labels.T:
        train.set_label(np.sqrt(label))
        model = xgb.train(params, train, num_boost_round=110)
        prediction = np.maximum(0, model.inplace_predict(current))
        predictions.append(prediction**2 * scale)
    return predictions


def seasonal_invoice_counts(windows, month):
    """Use last year's calendar-month invoice frequency as a demand feature."""
    first = month_start(month)
    previous = first.replace(year=first.year - 1)
    start = (previous - windows.start).days
    if start < 0:
        return np.full((len(windows.revenue), 2), np.nan)
    end = (next_month(previous.strftime("%Y-%m")) - windows.start).days
    invoices = windows.totals[2]
    seasonal = invoices[:, end] - invoices[:, start]
    earlier = max(0, start - 56)
    usual = (invoices[:, start] - invoices[:, earlier]) * (end - start) / max(1, start - earlier)
    ratio = np.log((seasonal + 3) / (usual + 3)) if start > 0 else np.full(len(seasonal), np.nan)
    return np.column_stack((np.log1p(seasonal), ratio))


def generate_repeat(windows, months, products, *, source, seasonal_return=False):
    buyers = load_buyer_history(source, products, windows)
    if not len(buyers.product):
        raise ValueError("Repeat-purchase model requires known customers in the cohort")
    first = pd.Period(windows.start, freq="M") + 4
    if months[0] < str(first + 3):
        raise ValueError("Repeat-purchase model requires three closed training months")
    pair_history = deque(maxlen=8)
    product_history = []
    predictions = {}
    for month in (str(period) for period in pd.period_range(first, months[-1], freq="M")):
        start = (month_start(month) - windows.start).days
        end = (next_month(month) - windows.start).days
        indices, signals, active_pairs = buyers.sample(start, end, seasonal_return=seasonal_return)
        core, seasonal, scale, _ = windows.features(start, end)
        product_features = np.column_stack((core, seasonal, signals))
        if seasonal_return:
            product_features = np.column_stack(
                (product_features, seasonal_invoice_counts(windows, month))
            )
        if month in months:
            pair_revenue = fit_repeat(pair_history, active_pairs)
            repeat = buyers.aggregate(active_pairs.products, pair_revenue)
            total, pooled_repeat, other = fit_product(product_history, product_features, scale)
            predictions[month] = {
                "pooled_product": total,
                "pooled_components": pooled_repeat + other,
                "repeat_pairs_plus_other": repeat + other,
                "repeat_pair_correction": np.maximum(0, total + 0.5 * (repeat - pooled_repeat)),
            }
            print(month, "active pairs", len(indices), flush=True)

        # Only subsequent forecast origins use these labels.
        observed_pairs = buyers.pairs.value(start, end)[indices]
        repeat_actual = buyers.aggregate(active_pairs.products, observed_pairs)
        actual = windows.actual(start, end)
        other_actual = actual - repeat_actual
        if np.any(other_actual < 0):
            raise ValueError(f"Buyer revenue cannot exceed product revenue in {month}")
        product_labels = np.column_stack((actual, repeat_actual, other_actual)) / scale[:, None]
        product_history.append((product_features, scale, product_labels))
        pair_history.append((active_pairs, observed_pairs))
    return predictions


if __name__ == "__main__":
    parser = experiment_parser(__doc__)
    parser.add_argument("--seasonal-return", action="store_true")
    args = parser.parse_args()
    run(
        args,
        generate=partial(generate_repeat, source=args.csv, seasonal_return=args.seasonal_return),
    )
