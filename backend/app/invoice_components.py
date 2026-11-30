"""Split invoice revenue into typical sales and unusually large order amounts."""

import csv
from collections import defaultdict

import numpy as np
import xgboost as xgb
from scipy.sparse import coo_matrix

from app.canonical_csv import money_units


def invoice_components(path, entities, months):
    # Multiple lines for the same product on one invoice form one order amount.
    invoices = defaultdict(lambda: defaultdict(int))
    entity_index = {entity: index for index, entity in enumerate(entities)}
    month_index = {month: index for index, month in enumerate(months)}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            entity = entity_index.get(row["product_id"])
            month = month_index.get(row["sale_date"][:7])
            if entity is not None and month is not None:
                invoices[entity, month][row["invoice_no"]] += money_units(row["revenue"])
    result = np.zeros((len(entities), len(months), 4))
    for entity in range(len(entities)):
        past = []
        for month in range(len(months)):
            values = np.asarray(list(invoices[entity, month].values()))
            previous = [v for v in past[-6:] if len(v)]
            if previous and len(values):
                threshold = np.quantile(np.concatenate(previous), 0.90)
                excess = np.maximum(0, values - threshold)
                result[entity, month] = (
                    values.sum() - excess.sum(),
                    excess.sum(),
                    len(values),
                    (excess > 0).sum(),
                )
            else:
                result[entity, month] = values.sum(), 0, len(values), 0
            past.append(values)
    return result


def split_forecast(history, buyer_signals=None):
    rows, labels, weights = [], [], []
    for end in range(4, history.shape[1] + 1):
        recent = history[:, max(0, end - 6) : end]
        scale = np.maximum(10000, recent[:, :, :2].sum(axis=2).mean(axis=1))
        counts = np.maximum(1, recent[:, :, 2].mean(axis=1))
        columns = [np.log1p(scale / 10000), np.log1p(counts)]
        for window in (1, 2, 4, 6):
            window_mean = recent[:, -window:].mean(axis=1)
            columns.extend(
                [
                    window_mean[:, 0] / scale,
                    window_mean[:, 1] / scale,
                    window_mean[:, 2] / counts,
                    window_mean[:, 3] / counts,
                ]
            )
        if buyer_signals is not None:
            columns.extend(buyer_signals[:, end - 1].T)
        matrix = np.column_stack(columns)
        if end < history.shape[1]:
            rows.append(matrix)
            labels.append(np.log1p(history[:, end, :2] / scale[:, None]))
            weights.append(scale / 10000)
    train = xgb.DMatrix(np.concatenate(rows), weight=np.concatenate(weights), nthread=1)
    target = np.concatenate(labels)
    future = xgb.DMatrix(matrix, nthread=1)
    forecast = np.zeros(len(scale))
    for component in range(2):
        train.set_label(target[:, component])
        model = xgb.train(
            dict(
                objective="reg:squarederror",
                max_depth=3,
                tree_method="hist",
                eta=0.07,
                seed=42,
                nthread=1,
            ),
            train,
            num_boost_round=100,
        )
        forecast += np.maximum(0, np.expm1(model.predict(future))) * scale
    return forecast[:, None]


def indexed_buyer_baskets(path, entities, months):
    """Index monthly spending by buyer and product; missing buyer IDs form a separate total."""
    people = {"": 0}
    products = {entity: i for i, entity in enumerate(entities)}
    buckets = {month: defaultdict(int) for month in months}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            month = row["sale_date"][:7]
            product = products.get(row["product_id"])
            if product is None or month not in buckets:
                continue
            buyer = people.setdefault(row["customer_id"], len(people))
            buckets[month][buyer, product] += money_units(row["revenue"])
    matrices = []
    for month in months:
        entries = buckets[month]
        buyers, items = zip(*entries, strict=True) if entries else ([], [])
        matrix = coo_matrix(
            (list(entries.values()), (buyers, items)), shape=(len(people), len(entities))
        )
        matrices.append(matrix.tocsr())
    return matrices, people


def buyer_baskets(path, entities, months):
    return indexed_buyer_baskets(path, entities, months)[0]


def basket_forecast(months):
    """Project buyer spending onto historical baskets, with a higher weight on recent purchases."""
    recent = sum(months[-3:])
    previous = sum(months[-6:-3])
    mix = recent + 0.35 * previous
    recent_total = np.asarray(recent.sum(axis=1)).ravel()
    past_total = np.asarray(previous.sum(axis=1)).ravel()
    # Blend short and six-month rates to limit the impact of isolated high-spend months.
    expected = (recent_total + 0.5 * past_total) / 4.5
    shares = expected / np.maximum(1, np.asarray(mix.sum(axis=1)).ravel())
    return np.asarray(mix.T @ shares).reshape(-1, 1)


def repeat_buyer_signals(baskets):
    """Measure how much of each product's demand comes from returning buyers."""
    rows = []
    for month, current in enumerate(baskets):
        recent = baskets[max(0, month - 6) : month]
        if recent:
            prior = sum(recent)
            # Row zero pools anonymous transactions and cannot identify returning buyers.
            repeat = current[1:].multiply(prior[1:].sign())
            known_revenue = np.asarray(repeat.sum(axis=0)).ravel()
            known_count = np.asarray(repeat.sign().sum(axis=0)).ravel()
        else:
            known_revenue = known_count = np.zeros(current.shape[1])
        total = np.asarray(current.sum(axis=0)).ravel()
        count = np.asarray(current[1:].sign().sum(axis=0)).ravel()
        rows.append(
            np.column_stack(
                (
                    known_revenue / np.maximum(total, 1),
                    known_count / np.maximum(count, 1),
                    np.log1p(count - known_count),
                )
            )
        )
    return np.stack(rows, axis=1)
