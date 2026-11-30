"""Reconcile the canonical data and score existing methods at every fixed horizon."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from dataclasses import replace
from decimal import Decimal
from math import isclose
from pathlib import Path

from app.backtest import fixed_origin_rows
from app.baselines import Baseline, future_months
from app.fixed_horizon_revenue import activity_predictions
from app.forecast_metrics import fixed_horizon_metrics
from app.model_series import load_snapshot
from app.pooled_features import prepare_pooled_features

DIMENSIONS = {"country": "country", "product": "product_id", "customer": "customer_id"}
SCOPES = ("company", *DIMENSIONS)
CHARGE_CODES = {"POST", "DOT", "C2", "M", "BANK CHARGES", "AMAZONFEE", "CRUK", "S"}
GBP = 10_000


def scan_canonical(path, profile):
    """Independently aggregate order lines and quantify known coverage issues."""
    sums = {scope: defaultdict(Counter) for scope in SCOPES}
    missing = {scope: Counter() for scope in DIMENSIONS}
    row_months, charge_codes = Counter(), Counter()
    overlap = defaultdict(Counter)
    fields = ("invoice_no", "sale_date", *DIMENSIONS.values(), "quantity", "unit_price", "revenue")
    sheets = sorted(profile["sheets"].items(), key=lambda item: item[1]["min_date"])
    overlap_start = max(sheet["min_date"] for _, sheet in sheets)
    overlap_end = min(sheet["max_date"] for _, sheet in sheets)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            month = row["sale_date"][:7]
            row_months[month] += 1
            quantity = int(row["quantity"])
            unit_price = Decimal(row["unit_price"])
            revenue = Decimal(row["revenue"])
            if quantity <= 0 or unit_price <= 0 or row["invoice_no"].upper().startswith("C"):
                raise ValueError("An excluded transaction entered the canonical snapshot")
            amount = int(revenue * GBP)
            if revenue != unit_price * quantity or Decimal(amount) / GBP != revenue:
                raise ValueError(
                    "Canonical line revenue failed currency and quantity reconciliation"
                )
            sums["company"]["company"][month] += amount
            for scope, field in DIMENSIONS.items():
                if entity := row[field].strip():
                    sums[scope][entity][month] += amount
                else:
                    missing[scope][month] += amount
            if row["product_id"] in CHARGE_CODES:
                charge_codes[row["product_id"]] += amount
            if overlap_start <= row["sale_date"] <= overlap_end:
                overlap[row["source_sheet"]][tuple(row[field] for field in fields)] += 1
    if sum(row_months.values()) != profile["canonical_rows"]:
        raise ValueError("CSV row count disagrees with the profile")
    repeated = Counter()
    if len(sheets) == 2:
        repeated = overlap[sheets[0][0]] & overlap[sheets[1][0]]
    shared_revenue = sum(int(Decimal(row[-1]) * GBP) * n for row, n in repeated.items())
    per_month = sums["company"]["company"]
    for scope in DIMENSIONS:
        identified = Counter()
        for series in sums[scope].values():
            identified.update(series)
        if identified + missing[scope] != per_month:
            raise ValueError(f"Named and unattributed totals do not match company for {scope}")
    audit = {
        "rows": sum(row_months.values()),
        "row_count_by_month": dict(sorted(row_months.items())),
        "unattributed_revenue_gbp": {
            scope: sum(values.values()) / GBP for scope, values in missing.items()
        },
        "company_revenue_gbp": sum(per_month.values()) / GBP,
        "selected_charge_codes_revenue_gbp": {
            code: value / GBP for code, value in charge_codes.most_common()
        },
        "cross_sheet_identical_content": {
            "start": overlap_start,
            "end": overlap_end,
            "row_pairs": sum(repeated.values()),
            "one_copy_revenue_gbp": shared_revenue / GBP,
            "one_copy_share_of_start_month": shared_revenue / per_month[overlap_start[:7]],
        },
    }
    return sums, audit, repeated


def horizon_metrics(rows):
    """Reconcile each reported WAPE against integer GBP units."""
    result = fixed_horizon_metrics(rows)
    totals, errors = Counter(), Counter()
    for row in rows:
        actual, prediction = round(row.actual * GBP), round(row.prediction * GBP)
        totals[row.horizon] += actual
        errors[row.horizon] += abs(actual - prediction)
    manual_total, manual_error = 0, 0
    for step, metric in result["pooled_prefix"].items():
        manual_total += totals[step]
        manual_error += errors[step]
        expected = manual_error / manual_total * 100 if manual_total else None
        computed = metric["wape_percent"]
        if expected != computed and (
            expected is None or computed is None or not isclose(expected, computed)
        ):
            raise ValueError("WAPE failed the independent fixed-point check")
    return result


def existing_methods(training, horizon):
    return {
        **activity_predictions(training, horizon),
        "naive": Baseline.fit("naive", training).forecast(horizon),
    }


def sensitivity_snapshot(snapshot, repeated):
    """Remove exactly one matched source copy in memory for a separate sensitivity run."""
    series = {
        scope: {entity: values.copy() for entity, values in entities.items()}
        for scope, entities in snapshot.series.items()
    }
    for (_, day, country, product, customer, _, _, revenue), count in repeated.items():
        value = int(Decimal(revenue) * GBP) * count
        month = day[:7]
        for scope, entity in zip(SCOPES, ("company", country, product, customer), strict=True):
            if entity:
                remaining = series[scope][entity][month] - value
                if remaining:
                    series[scope][entity][month] = remaining
                else:
                    del series[scope][entity][month]
    return replace(snapshot, series=series)


def audited_forecasts(snapshot, experiment, archive, *, sensitivity=None):
    coverage = {}
    for scope in SCOPES:
        scope_series = snapshot.series[scope]
        entities = (
            ("company",)
            if scope == "company"
            else prepare_pooled_features(snapshot, experiment, scope).eligible_entities
        )
        included = set(entities)
        coverage[scope] = {
            "eligible_entities": len(entities),
            "observed_entities": len(scope_series),
            "origins": {},
        }
        for fit_key, horizon in (("development_fit", 12), ("test_fit", 6)):
            fit = experiment[fit_key]
            months = future_months(fit["end"], horizon)
            scoring = {"start": months[0], "end": months[-1], "horizon": horizon}
            rows = fixed_origin_rows(
                snapshot,
                scope,
                entities,
                fit,
                scoring,
                existing_methods,
                experiment_id="four-scope-historical-audit",
            )
            total = sum(
                sum(series.get(month, 0) for month in months) for series in scope_series.values()
            )
            cohort = sum(
                sum(series.get(month, 0) for month in months)
                for entity, series in scope_series.items()
                if entity in included
            )
            zero = sum(
                not any(scope_series[key].get(month, 0) for month in months) for key in entities
            )
            scores = {method: horizon_metrics(forecasts) for method, forecasts in rows.items()}
            if scope in archive:
                partition = "validation" if fit_key == "development_fit" else "test"
                published = archive[scope][partition]["metrics"]["seasonal_naive"]
                recomputed = scores["seasonal_naive"]["pooled_prefix"][6]
                if not all(
                    isclose(recomputed[key], published[f"{key}_gbp"]) for key in ("mae", "rmse")
                ) or any(
                    recomputed[key] != published[key] for key in ("observations", "zero_actuals")
                ):
                    raise ValueError(f"Archived F09 seasonal-naive scores changed for {scope}")
            coverage[scope]["origins"][fit["end"]] = {
                "covered_months": months,
                "cohort_share_of_named_revenue": cohort / total,
                "cohort_entities_without_sales": zero,
                "methods": scores,
            }
            if sensitivity is not None:
                changed_rows = fixed_origin_rows(
                    sensitivity,
                    scope,
                    entities,
                    fit,
                    scoring,
                    existing_methods,
                    experiment_id="four-scope-cross-sheet-sensitivity",
                )
                coverage[scope]["origins"][fit["end"]]["cross_sheet_sensitivity"] = {
                    method: horizon_metrics(forecasts) for method, forecasts in changed_rows.items()
                }
    return coverage


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("csv", "profile", "experiment", "output"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    profile = json.loads(args.profile.read_text(encoding="utf-8-sig"))
    experiment = json.loads(args.experiment.read_text(encoding="utf-8-sig"))
    archive = json.loads(
        Path(__file__).with_name("f09-evaluation.json").read_text(encoding="utf-8")
    )
    sums, data, repeated = scan_canonical(args.csv, profile)
    snapshot = load_snapshot(args.csv, args.profile)
    if sums != snapshot.series:
        raise ValueError("Canonical aggregation differs from the application at entity-month level")
    report = {
        "classification": "seen_historical_audit",
        "canonical_sha256": profile["canonical_sha256"],
        "data": data,
        "scopes": audited_forecasts(
            snapshot, experiment, archive, sensitivity=sensitivity_snapshot(snapshot, repeated)
        ),
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
