import pytest

from app.pooled_experiment import recursive_forecast, select_method


def test_recursive_prediction_only_uses_preceding_forecasts_and_clips_negative():
    inputs = []

    def predict(features):
        inputs.append(features[0])
        return [-4.0 if len(inputs) == 1 else 12.34567]

    forecasts = recursive_forecast(
        {"A": {"2020-01": 10000, "2020-02": 20000, "2020-03": 30000}},
        {"A": 0},
        ["2020-04", "2020-05", "2020-06"],
        predict,
    )
    assert forecasts["A"] == [0, 123457, 123457]
    assert inputs[0][1:5] == [3, 2, 1, 2]
    assert inputs[1][1:5] == [0, 3, 2, pytest.approx(5 / 3)]
    assert inputs[2][1] == pytest.approx(12.3457)


@pytest.mark.parametrize(
    ("mae", "rmse", "expected"),
    [(90, 111, "seasonal_naive"), (96, 100, "seasonal_naive"), (90, 110, "xgboost")],
)
def test_validation_promotion_requires_both_thresholds(mae, rmse, expected):
    baseline = {"metrics": {"mae_gbp": 100, "rmse_gbp": 110}}
    selection = select_method(
        {"naive": baseline, "seasonal_naive": baseline},
        [{"metrics": {"mae_gbp": mae, "rmse_gbp": rmse}, "hyperparameters": {"max_depth": 2}}],
        {
            "baseline_tie_winner": "seasonal_naive",
            "minimum_relative_mae_improvement": 0.05,
            "require_rmse_no_worse": True,
        },
    )
    assert selection["method"] == expected
