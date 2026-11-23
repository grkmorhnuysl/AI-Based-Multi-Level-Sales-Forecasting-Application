"""Evaluate coherent company and country forecasts with an explicit remainder."""

from collections import defaultdict
from dataclasses import replace
from math import fsum, isclose

from app.forecast_metrics import compare, summarize


def reconcile_company_country(company, countries, *, remainder_entity, weights):
    """Compare bottom-up totals and top-down allocation on the same actuals."""
    company, countries = tuple(company), tuple(countries)
    summarize(company)
    summarize(countries)
    if company[0].scope != "company" or countries[0].scope != "country":
        raise ValueError("Reconciliation requires company and country observations")
    members = {row.entity for row in countries}
    if remainder_entity not in members or members != set(weights):
        raise ValueError("Expected weights for each country and the explicit remainder")
    if any(type(weight) is not int or weight < 0 for weight in weights.values()):
        raise ValueError("Weights must be nonnegative historical fixed-point amounts")
    total_weight = sum(weights.values())
    if not total_weight:
        raise ValueError("Historical allocation requires positive volume")

    def key(row):
        return row.origin, row.target_month

    grouped = defaultdict(list)
    for row in countries:
        grouped[key(row)].append(row)
    if len(grouped) != len(company) or len({row.entity for row in company}) != 1:
        raise ValueError("Expected one company forecast for each country forecast window")
    bottom_up, allocated = [], []
    for total in company:
        group = grouped.get(key(total), ())
        if {row.entity for row in group} != members or any(
            (row.experiment_id, row.fold, row.unit) != (total.experiment_id, total.fold, total.unit)
            for row in group
        ):
            raise ValueError("Company and country windows must match")
        if not isclose(fsum(row.actual for row in group), total.actual, rel_tol=0, abs_tol=1e-8):
            raise ValueError("Country actuals and remainder must sum to company actual")
        bottom_up.append(replace(total, prediction=fsum(row.prediction for row in group)))
        allocated.extend(
            replace(row, prediction=total.prediction * weights[row.entity] / total_weight)
            for row in group
        )
    return {
        "bottom_up": compare(company, bottom_up),
        "historical_share": compare(countries, allocated),
    }
