# Klasik deney yolunda son değer veya son yıl saklanır. AutoML de buradaki metrics ile ölçülür.
"""Deterministic naive and seasonal-naive forecasting in GBP fixed-point units."""

import json
import math
from dataclasses import dataclass
from pathlib import Path

from app.forecast_metrics import percentage_errors
from app.model_series import Series, indexed_month, month_index

ALGORITHMS = ("naive", "seasonal_naive")


@dataclass(frozen=True)
class Baseline:
    algorithm: str
    fit_start: str
    fit_end: str
    tail: tuple[int, ...]

    @classmethod
    def fit(cls, algorithm: str, series: Series) -> "Baseline":
        if algorithm not in ALGORITHMS or not series:
            raise ValueError("Expected a known baseline and at least one complete month")
        months = sorted(series)
        indices = [month_index(month) for month in months]
        if indices != list(range(indices[0], indices[-1] + 1)):
            raise ValueError("Baseline fitting requires consecutive complete months")
        length = 12 if algorithm == "seasonal_naive" else 1
        if len(months) < length:
            raise ValueError(f"{algorithm} requires at least {length} complete months")
        return cls(algorithm, months[0], months[-1], tuple(series[m] for m in months[-length:]))

    def forecast(self, horizon: int) -> list[int]:
        if horizon < 1:
            raise ValueError("Forecast horizon must be positive")
        return [self.tail[step % len(self.tail)] for step in range(horizon)]

    def save(self, path: Path) -> None:
        document = {
            "version": 1,
            "algorithm": self.algorithm,
            "fit_start": self.fit_start,
            "fit_end": self.fit_end,
            "tail": self.tail,
        }
        path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "Baseline":
        return cls.decode(path.read_bytes())

    @classmethod
    def decode(cls, payload: bytes) -> "Baseline":
        document = json.loads(payload)
        if document["version"] != 1 or document["algorithm"] not in ALGORITHMS:
            raise ValueError("Unsupported baseline artifact")
        tail = tuple(document["tail"])
        length = 12 if document["algorithm"] == "seasonal_naive" else 1
        start = month_index(document["fit_start"])
        end = month_index(document["fit_end"])
        if (
            len(tail) != length
            or end - start + 1 < length
            or any(type(value) is not int or value < 0 for value in tail)
        ):
            raise ValueError("Invalid baseline artifact")
        return cls(document["algorithm"], document["fit_start"], document["fit_end"], tail)


def future_months(origin: str, horizon: int) -> list[str]:
    start = month_index(origin) + 1
    return [indexed_month(index) for index in range(start, start + horizon)]


# Ayları birebir eşleştir. WAPE toplam hatayı, MAPE tek tek oranları kullanır. Sıfır ay varsa
# MAPE tanımsızdır.
# BÖLÜM | MODEL BAŞARISI
# Gerçek ve tahmin edilen değerleri eşleştirir. MAE için mutlak hataların ortalamasını alır.
def metrics(actuals: list[int], predictions: list[int]) -> dict:
    pairs = list(zip(actuals, predictions, strict=True))
    if not pairs:
        raise ValueError("At least one scored observation is required")
    errors = [abs(actual - prediction) for actual, prediction in pairs]
    zeros = sum(actual == 0 for actual in actuals)
    return {
        "observations": len(errors),
        "zero_actuals": zeros,
        **percentage_errors(sum(actuals), sum(errors), sum(predictions) - sum(actuals)),
        "mae_gbp": sum(errors) / len(errors) / 10000,
        "rmse_gbp": math.sqrt(sum(error**2 for error in errors) / len(errors)) / 10000,
        "mape_percent": (
            None if zeros else 100 * sum(abs(a - p) / a for a, p in pairs) / len(pairs)
        ),
        "mape_reason": "ZeroActual" if zeros else None,
    }
