import csv
from datetime import date, timedelta

import pytest

from app.baselines import future_months
from app.forecast_jobs import EXPERIMENT
from app.forecast_promotion import annual_acceptance, annual_experiment, evaluate_scope
from app.m5_quantity_benchmark import read_monthly_units
from app.model_series import Snapshot


def test_annual_selection_uses_twelve_months_and_predeclared_thresholds():
    experiment = annual_experiment(EXPERIMENT, "2019-12")
    assert experiment["validation"] == {"start": "2020-12", "end": "2021-11", "horizon": 12}
    assert experiment["test"] == {"start": "2021-12", "end": "2022-11", "horizon": 12}

    months = future_months("2019-11", 36)
    complete = frozenset(months)
    revenue = [400_000, 50_000] * 6 + [200_000, 100_000] * 6 + [150_000] * 12
    observations = dict(zip(months, revenue, strict=True))
    snapshot = Snapshot(complete, frozenset(), {"product": {"p": observations}})
    result = evaluate_scope(snapshot, experiment, "product")
    candidate = result["selected_on_validation"]
    assert candidate == "median_12"
    assert result["test"][candidate]["observations"] == 12
    assert result["test"][candidate]["wape_percent"] == 0
    assert annual_acceptance(result, 10, None) == "missing_business_thresholds"
    assert annual_acceptance(result, 10, 5) == "passed"
    assert annual_acceptance({**result, "test_passed_relative_gate": False}, 10, 5) == "passed"

    shifted = {**observations, **dict.fromkeys(months[-12:], 200_000)}
    out_of_sample = Snapshot(complete, frozenset(), {"product": {"p": shifted}})
    shifted_result = evaluate_scope(out_of_sample, experiment, "product")
    assert shifted_result["validation"] == result["validation"]
    assert shifted_result["selected_on_validation"] == candidate
    assert annual_acceptance(shifted_result, 10, 5) == "failed"

    missing = Snapshot(complete - {months[-1]}, frozenset(), snapshot.series)
    with pytest.raises(ValueError, match="complete scoring window"):
        evaluate_scope(missing, experiment, "product")


def test_m5_aggregation_sums_stores_and_requires_a_complete_calendar(tmp_path):
    calendar = tmp_path / "calendar.csv"
    sales = tmp_path / "sales.csv"
    labels = [f"d_{step + 1}" for step in range(31)]
    with calendar.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["date", "d"])
        writer.writerows(
            [(date(2020, 1, 1) + timedelta(days=step), label) for step, label in enumerate(labels)]
        )
    with sales.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["item_id", "store_id", *labels])
        writer.writerow(["item", "first", *([2] * 31)])
        writer.writerow(["item", "second", *([3] * 31)])
    snapshot, stores = read_monthly_units(calendar, sales, "2020-01", "2020-01")
    assert stores == 2
    assert snapshot.series["product"]["item"]["2020-01"] == 155 * 10_000
    selected, stores = read_monthly_units(calendar, sales, "2020-01", "2020-01", "second")
    assert stores == 1
    assert selected.series["product"]["item"]["2020-01"] == 93 * 10_000
    with pytest.raises(ValueError, match="complete scoring period"):
        read_monthly_units(calendar, sales, "2020-01", "2020-02")
