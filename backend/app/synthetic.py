import csv
import hashlib
import io
import math
import random

from pydantic import BaseModel, Field

from app.automl_estimators import estimate
from app.canonical_csv import COLUMNS


class Scenario(BaseModel):
    seed: int = Field(ge=0, le=999999)
    years: int = Field(ge=3, le=10)
    products: int = Field(ge=1, le=50)
    volume: int = Field(ge=10, le=1000)
    growth: int = Field(ge=-30, le=40)
    season: int = Field(ge=0, le=100)
    peak: int = Field(ge=1, le=12)
    noise: int = Field(ge=0, le=80)
    gaps: int = Field(ge=0, le=85)
    promo: int = Field(ge=0, le=50)
    lift: int = Field(ge=0, le=300)
    shift: int = Field(ge=-90, le=150)
    price: int = Field(ge=1, le=500)
    inflation: int = Field(ge=-10, le=40)


def generate(s):
    rng = random.Random(s.seed)
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(COLUMNS)
    months, units, revenue = [], [], []
    row = 0
    for t in range(s.years * 12):
        m = t % 12 + 1
        month = f"{2026 - s.years + t // 12}-{m:02}"
        months.append(month)
        units.append(0)
        revenue.append(0)
        base = s.volume * (1 + s.growth / 100) ** (t / 12)
        base *= 1 + s.season / 100 * math.cos(math.tau * (m - s.peak) / 12)
        if t >= (s.years - 1) * 12:
            base *= 1 + s.shift / 100
        for p in range(s.products):
            noise, gap, promo = rng.gauss(0, 1), rng.random(), rng.random()
            q = round(
                base
                * (1 + noise * s.noise / 100)
                * (1 + s.lift / 100 if promo < s.promo / 100 else 1)
            )
            if gap < s.gaps / 100 or q <= 0:
                continue
            price = max(1, round(s.price * (1 + p / 20) * (1 + s.inflation / 100) ** (t / 12)))
            units[-1] += q
            revenue[-1] += q * price
            row += 1
            writer.writerow(
                [
                    month + "-15",
                    f"S{row}",
                    f"P{p + 1}",
                    f"C{p % 5 + 1}",
                    "UK",
                    q,
                    price,
                    q * price,
                    "Simulation",
                    row,
                    f"Product {p + 1}",
                ]
            )
    raw = out.getvalue().encode()
    meta = dict(
        schema_version="1",
        policy_version="positive-sales-gbp-v1",
        currency="GBP",
        canonical_sha256=hashlib.sha256(raw).hexdigest(),
        date_convention="source-local-calendar-date",
        source=dict(kind="synthetic", citation=s.model_dump_json()),
        coverage=dict(complete_months=months, partial_months=[], unknown_months=[]),
    )
    return raw, meta, units, revenue


def compare(values, end):
    actual = values[-12:]
    total = sum(actual)
    scores = {}
    for model in (
        "naive",
        "seasonal_naive",
        "moving_average",
        "weighted_average",
        "holt",
        "theta",
        "sba",
        "tsb",
        "drift",
        "median_12",
    ):
        pred = estimate(model, [v * 10000 for v in values[:-12]], end, {})
        errors = sum(abs(a * 10000 - b) for a, b in zip(actual, pred, strict=True))
        scores[model] = errors / 100 / total if total else None
    return scores
