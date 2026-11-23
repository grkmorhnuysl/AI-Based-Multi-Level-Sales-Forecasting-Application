from app.backtest_strategies import compare_strategies, fit_strategies
from app.baselines import future_months
from app.model_series import Snapshot


def test_cutoff_recursive_feedback_and_ablation():
    months = future_months("2020-12", 44)
    cutoff = months[39]
    history = dict.fromkeys(months, 1)
    history[cutoff] = 5

    def fit(rows):
        assert all(target <= 5 for _, target in rows)
        return lambda features: features.get("lag_1", 0) + 1

    snapshot = Snapshot(frozenset(months), frozenset(), {"product": {"p": history}})
    result = compare_strategies(
        snapshot,
        "product",
        ["p"],
        {"start": months[0], "end": cutoff},
        {"start": months[40], "end": months[43], "horizon": 4},
        fit,
        experiment_id="fixture",
    )
    assert {"direct/all", "recursive/all", "recursive/lags"} <= result["comparisons"].keys()
    history.update(dict.fromkeys(months[40:], 999))
    forecasts = fit_strategies({"p": history}, cutoff, 4, fit)["predictions"]
    assert forecasts["recursive"]["p"] == [6, 7, 8, 9]
    assert forecasts["direct"]["p"] == [6, 6, 6, 6]
