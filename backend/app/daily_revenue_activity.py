"""Purchase activity features measured strictly before the forecast month."""

import csv
from bisect import bisect_left
from collections import Counter, defaultdict
from datetime import date
from itertools import accumulate

from app.canonical_csv import money_units

COLUMNS = {"product": "product_id", "customer": "customer_id"}


def load_daily_activity(path, entities_by_scope, last_target):
    by_scope = {scope: defaultdict(Counter) for scope in entities_by_scope}
    boundary = last_target + "-01"
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            timestamp = row["sale_date"]
            if timestamp >= boundary:
                continue
            for scope, entities in entities_by_scope.items():
                entity = row[COLUMNS[scope]].strip()
                if entity in entities:
                    ordinal = date.fromisoformat(timestamp).toordinal()
                    by_scope[scope][entity][ordinal] += money_units(row["revenue"])
    indexed = {}
    for scope, group in by_scope.items():
        indexed[scope] = {}
        for entity, series in group.items():
            days = sorted(series)
            cumulative = [0, *accumulate(series[day] for day in days)]
            indexed[scope][entity] = (days, cumulative)
    return indexed


def activity_features(activity, month, scale):
    days, cumulative = activity
    boundary = date.fromisoformat(month + "-01").toordinal()
    end = bisect_left(days, boundary)
    gap = min(180, boundary - days[end - 1]) if end else 180
    features = [gap]
    for window in (7, 14, 28, 56):
        start = bisect_left(days, boundary - window, hi=end)
        features.extend((end - start, (cumulative[end] - cumulative[start]) / scale))
    return features
