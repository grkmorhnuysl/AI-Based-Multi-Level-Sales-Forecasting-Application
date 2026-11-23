from dataclasses import replace

import pytest

from app.backtest_intervals import evaluate_intervals
from app.forecast_metrics import ForecastObservation
from app.simple_backtest import select_validation_method


def test_interval_calibration_rejects_overlap_and_reports_sparse_horizons():
    row = ForecastObservation(
        "fixture", "calibration", "product", "sample", "2023-01", "2023-02", 1, 2, 1, "GBP"
    )
    calibration = [replace(row, entity=str(i)) for i in range(20)]
    scoring = replace(row, fold="scoring", origin="2023-02", target_month="2023-03", actual=3)
    later = replace(scoring, target_month="2023-04", horizon=2)
    result = evaluate_intervals([calibration], [scoring, later])
    assert result["1"]["95"]["radius"] == 1
    assert result["1"]["80"]["coverage_percent"] == 0
    assert result["1"]["80"]["mean_width"] == 2
    assert result["2"]["95"]["reason"] == "InsufficientCalibration"
    with pytest.raises(ValueError, match="earlier"):
        evaluate_intervals([[scoring]], [scoring])


def test_validation_keeps_incumbent_when_better_mae_has_excessive_bias():
    report = {
        method: {
            "comparison": {
                "candidate": {
                    "mae": mae,
                    "rmse": mae,
                    "wape_percent": mae,
                    "bias_percent": bias,
                }
            }
        }
        for method, mae, bias in (("baseline", 20, 0), ("candidate", 10, -15))
    }
    policy = {"incumbent": "baseline", "min_mae_gain": 0.05, "max_wape": 30}
    failed = select_validation_method(report, **policy, max_absolute_bias=10)
    assert failed["selected"] == "baseline"
    assert failed["checks"]["candidate"]["bias"] is False
    assert (
        select_validation_method(report, **policy, max_absolute_bias=20)["selected"] == "candidate"
    )
