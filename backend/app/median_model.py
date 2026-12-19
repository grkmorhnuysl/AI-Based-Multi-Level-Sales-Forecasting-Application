# Klasik deneyde son yılın medyanını kullanan tahminin dosya biçimini yönetir.
"""Artifact support for the experimental twelve-month revenue median."""

import json
from fractions import Fraction

from app.baselines import Baseline
from app.model_series import month_index

MEDIAN_12 = "median_12"
MEDIAN_SCOPES = ("product", "customer")


def fit_median(series):
    seasonal = Baseline.fit("seasonal_naive", series)
    ordered = sorted(seasonal.tail)
    centre = round(Fraction(ordered[5] + ordered[6], 2))
    return Baseline(MEDIAN_12, seasonal.fit_start, seasonal.fit_end, (centre,))


def decode_median(payload):
    document = json.loads(payload)
    start, end = document["fit_start"], document["fit_end"]
    tail = tuple(document["tail"])
    if (
        document["version"] != 1
        or document["algorithm"] != MEDIAN_12
        or len(tail) != 1
        or type(tail[0]) is not int
        or tail[0] < 0
        or month_index(end) - month_index(start) + 1 < 12
    ):
        raise ValueError("Invalid median artifact")
    return Baseline(MEDIAN_12, start, end, tail)
