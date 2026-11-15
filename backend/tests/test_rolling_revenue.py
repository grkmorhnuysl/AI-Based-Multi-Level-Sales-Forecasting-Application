from app.baselines import future_months
from app.forecast_jobs import EXPERIMENT
from app.model_series import Snapshot
from app.rolling_revenue import evaluate, fit_scale


def test_weighted_scaling_and_later_outcomes_do_not_affect_selection():
    assert fit_scale([(5, 10), (10, 100), (50, 20)]) == 0.1
    assert fit_scale([(20, 0)]) == 1.0
    months = future_months("2009-11", 18)
    history = dict.fromkeys(months, 100)
    observed = Snapshot(frozenset(months), frozenset(), {"product": {"P": history}})
    changed = Snapshot(
        observed.complete,
        observed.partial,
        {"product": {"P": {**history, "2011-05": 500}}},
    )
    before = evaluate(observed, EXPERIMENT, "product")
    after = evaluate(changed, EXPERIMENT, "product")
    assert before["selection"] == after["selection"]
    assert before["later_calibrated"]["tsb"]["scale"] == after["later_calibrated"]["tsb"]["scale"]
    assert before["later_comparison"] != after["later_comparison"]

    assert before["later_direct_cohort"]["selected"] == after["later_direct_cohort"]["selected"]
    before_scale = before["later_direct_cohort"]["calibrated_metrics"]["scale"]
    after_scale = after["later_direct_cohort"]["calibrated_metrics"]["scale"]
    assert before_scale == after_scale
    assert after["later_reliability_coverage"]["regular"]["revenue_coverage_percent"] == 100
