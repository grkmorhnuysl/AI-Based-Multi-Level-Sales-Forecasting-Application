# Aylık model ve deneylerde takvim anahtarını ardışık sayıya çevirerek yıl sınırında ay farkı
# hesaplar.
"""Read a verified canonical snapshot for local analysis and model evaluation."""

import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from app.canonical_csv import money_units
from app.monthly_sales import DIMENSIONS

Series = dict[str, int]


@dataclass(frozen=True)
class Snapshot:
    complete: frozenset[str]
    partial: frozenset[str]
    series: dict[str, dict[str, Series]]


def load_snapshot(csv_path: Path, profile_path: Path, *, through: str | None = None) -> Snapshot:
    profile = json.loads(profile_path.read_text(encoding="utf-8-sig"))
    by_scope = {scope: defaultdict(Counter) for scope in ("company", *DIMENSIONS)}
    with csv_path.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != profile["canonical_sha256"]:
            raise ValueError("Canonical CSV does not match the profile SHA-256")
        source.seek(0)
        with io.TextIOWrapper(source, encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                month = row["sale_date"][:7]
                if through is not None and month > through:
                    continue
                units = money_units(row["revenue"])
                by_scope["company"]["company"][month] += units
                for scope, field in DIMENSIONS.items():
                    if entity := row[field].strip():
                        by_scope[scope][entity][month] += units

    coverage = profile["coverage"]
    return Snapshot(
        frozenset(coverage["complete_months"]),
        frozenset(coverage["partial_months"]),
        {
            scope: {entity: dict(series) for entity, series in group.items()}
            for scope, group in by_scope.items()
        },
    )


def month_index(month: str) -> int:
    month_start = date.fromisoformat(month + "-01")
    return month_start.year * 12 + month_start.month - 1


def indexed_month(index: int) -> str:
    year, number = divmod(index, 12)
    return f"{year:04d}-{number + 1:02d}"


def covered_series(observations: Series, complete: frozenset[str], start: str, end: str) -> Series:
    """Build model inputs or scoring targets from complete months within an inclusive window."""
    first = min((month for month in observations if month <= end), default=None)
    if first is None:
        return {}
    return {
        month: observations.get(month, 0)
        for month in sorted(complete)
        if max(first, start) <= month <= end
    }


def lag_windows(series: Series):
    """Yield only targets with the preceding three consecutive covered months."""
    for month, actual in sorted(series.items()):
        index = month_index(month)
        previous = [series.get(indexed_month(index - step)) for step in (1, 2, 3)]
        if all(value is not None for value in previous):
            yield month, actual, previous
