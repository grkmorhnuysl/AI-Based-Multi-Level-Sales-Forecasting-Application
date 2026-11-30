"""Score the narrow BPS validation diagnostic without reading the holdout year."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from statistics import median

from app.forecast_metrics import ForecastObservation, fixed_horizon_metrics
from profile_bps_development import CUTOFF, day, rows

SCOPES = ("supplier_total", "buyer_region", "product", "buyer_institution")


def matching(paths, supplier_hash, *, training):
    groups = {scope: defaultdict(Counter) for scope in SCOPES}
    seen = set()
    for path in paths:
        for row in rows(path):
            if (
                hashlib.sha256(row["cnpj_fornecedor"].encode()).hexdigest()
                != supplier_hash
            ):
                continue
            try:
                purchased = day(row["dt_compra"])
                reported = day(row["dt_insercao"]) if training else purchased
                amount = Decimal(row["vl_preco_total"])
                price = Decimal(row["vl_preco_unitario"])
                quantity = Decimal(row["qt_medicamento"])
            except (InvalidOperation, ValueError):
                continue
            if training:
                if (
                    purchased.year not in (2021, 2022)
                    or not purchased <= reported <= CUTOFF
                ):
                    continue
            elif purchased.year != 2023:
                raise ValueError("Only the separate 2023 validation archive is allowed")
            keys = (
                "supplier",
                row["sg_uf"],
                (row["co_catmat"], row["un_fornecimento"]),
                row["cnpj_instituicao"],
            )
            if (
                not all((*keys, *keys[2], row["co_seq_bps"]))
                or min(amount, price, quantity) <= 0
                or abs(amount - price * quantity) > Decimal("0.01")
            ):
                continue
            record = row["co_seq_bps"]
            if record in seen:
                continue
            seen.add(record)
            for scope, key in zip(SCOPES, keys, strict=True):
                groups[scope][key][purchased.isoformat()[:7]] += amount
    return groups


def evaluate(training, validation):
    months = [f"2023-{month:02}" for month in range(1, 13)]
    recent = [f"2022-{month:02}" for month in range(1, 13)]
    early = [f"2021-{month:02}" for month in range(1, 13)]
    result = {}
    for scope in SCOPES:
        entities = [
            key
            for key, series in training[scope].items()
            if recent[0] in series and sum(series[month] > 0 for month in recent) >= 6
        ]
        series_predictions = defaultdict(list)
        for key in entities:
            prior = training[scope][key]
            year = [float(prior[month]) for month in recent]
            level = 0.5 * (median(year) + median(year[-6:]))
            for step, target in enumerate(months, 1):
                actual = float(validation[scope].get(key, Counter())[target])
                for name, prediction in (
                    ("seasonal_naive", year[step - 1]),
                    (
                        "two_year_same_month_mean",
                        (float(prior[early[step - 1]]) + year[step - 1]) / 2,
                    ),
                    ("recent_median_seasonal_blend", 0.5 * (level + year[step - 1])),
                ):
                    series_predictions[name].append(
                        ForecastObservation(
                            "bps-2023-diagnostic",
                            "validation",
                            scope,
                            str(key),
                            "2022-12",
                            target,
                            step,
                            actual,
                            prediction,
                            "BRL",
                        )
                    )
        covered = sum(
            sum(validation[scope].get(key, Counter()).values()) for key in entities
        )
        total = sum(sum(values.values()) for values in validation[scope].values())
        result[scope] = {
            "cohort_count": len(entities),
            "cohort_value_share": float(covered / total),
            "methods": {
                name: fixed_horizon_metrics(items)
                for name, items in series_predictions.items()
            },
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    directory = args.directory
    profile = json.loads(
        (directory / "development-profile.json").read_text(encoding="utf-8")
    )
    supplier_hash = profile["development_candidates"][0]["supplier_sha256"]
    training = matching(
        [directory / "2021.zip", directory / "2022.zip"], supplier_hash, training=True
    )
    validation = matching([directory / "2023.zip"], supplier_hash, training=False)
    result = {
        "classification": "restricted_validation_diagnostic",
        "scopes": evaluate(training, validation),
    }
    with (directory / "validation-diagnostic.json").open(
        "x", encoding="utf-8"
    ) as output:
        output.write(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
