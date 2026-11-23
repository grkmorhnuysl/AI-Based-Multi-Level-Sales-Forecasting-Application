from dataclasses import replace
from datetime import date

import pytest

from app.backtest_features import monthly_features, monthly_training_features, origin_activity
from app.backtest_policies import validation_policies
from app.backtest_reconciliation import reconcile_company_country
from app.backtest_scope_candidates import compare_scope_candidates
from app.baselines import future_months
from app.forecast_metrics import ForecastObservation
from app.model_series import Snapshot


def test_monthly_and_daily_features_exclude_future_data():
    months = future_months("2022-12", 14)
    series = dict.fromkeys(months, 0)
    series["2023-01"] = 12
    series["2023-12"] = 3
    series["2024-01"] = 999
    features = monthly_features(series, "2024-01")
    assert (features["lag_12"], features["lag_1"], features["mean_3"]) == (12, 3, 1)
    assert monthly_training_features({"a": series}, "2023-12") == ([], 1)
    assert len(monthly_training_features({"a": series}, "2024-01")[0]) == 1
    before = date(2023, 12, 31).toordinal()
    after = date(2024, 1, 1).toordinal()
    assert origin_activity(([before, after], [0, 2, 999]), "2023-12", 1) == (
        origin_activity(([before], [0, 2]), "2023-12", 1)
    )


def test_scope_candidates_share_scoring_rows():
    months = future_months("2022-12", 13)
    series = dict.fromkeys(months, 10_000)
    snapshot = Snapshot(
        frozenset(months), frozenset(), {"company": {"a": series}, "product": {"a": series}}
    )
    fit = {"start": months[0], "end": months[11]}
    scoring = {"start": months[12], "end": months[12], "horizon": 1}
    result = compare_scope_candidates(snapshot, "company", ["a"], fit, scoring, experiment_id="x")
    assert result["ets_damped"]["candidate"]["mae"] == 0
    result = compare_scope_candidates(snapshot, "product", ["a"], fit, scoring, experiment_id="x")
    assert set(result) == {"seasonal_naive", "sba", "tsb"}


def test_validation_only_policies_score_frozen_later_cohort():
    row = ForecastObservation("x", "v", "product", "a", "2023-12", "2024-01", 1, 10, 4, "GBP")
    later = replace(row, fold="later", origin="2024-01", target_month="2024-02", actual=100)
    validation = {"base": [row], "alt": [replace(row, prediction=6)]}
    scoring = {"base": [later], "alt": [replace(later, prediction=6)]}
    result = validation_policies(validation, scoring, "base", {"a": "rare"})
    assert (result["global_method"], result["segment_methods"], result["scale"]) == ("alt", {}, 1.5)
    assert result["calibrated"]["candidate"]["mae"] == 91
    with pytest.raises(ValueError, match="finish"):
        validation_policies(scoring, validation, "base", {"a": "rare"})


def test_company_country_reconciliation_checks_remainder_and_scores_both_directions():
    total = ForecastObservation("x", "v", "company", "all", "2023-12", "2024-01", 1, 10, 12, "GBP")
    country = replace(total, scope="country", entity="country-a", actual=8, prediction=7)
    remainder = replace(country, entity="remainder", actual=2, prediction=3)
    result = reconcile_company_country(
        [total],
        [country, remainder],
        remainder_entity="remainder",
        weights={"country-a": 3, "remainder": 1},
    )
    assert result["bottom_up"]["candidate"]["mae"] == 0
    assert result["historical_share"]["candidate"]["mae"] == 1
    with pytest.raises(ValueError, match="sum"):
        reconcile_company_country(
            [total],
            [country, replace(remainder, actual=0)],
            remainder_entity="remainder",
            weights={"country-a": 3, "remainder": 1},
        )
