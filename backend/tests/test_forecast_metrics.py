from dataclasses import replace

import pytest

from app.forecast_metrics import (
    ForecastObservation,
    compare,
    diagnostics,
    fixed_horizon_metrics,
    summarize,
)


def row(entity, month, horizon, actual, predicted):
    return ForecastObservation(
        "v2-test", "f1", "product", entity, "2020-11", month, horizon, actual, predicted, "GBP"
    )


def test_paired_metrics_and_origin_totals_preserve_monthly_error():
    rows = [row("a", "2020-12", 1, 10, 20), row("a", "2021-01", 2, 20, 10)]
    report = diagnostics(rows)
    assert report["overall"]["mae"] == 10
    assert report["overall"]["wape_percent"] == pytest.approx(200 / 3)
    assert report["overall"]["bias_percent"] == 0
    assert report["origin_totals"]["mae"] == 0
    assert report["by_horizon"]["1"]["mae"] == 10
    perfect = [replace(r, prediction=r.actual) for r in rows]
    assert compare(rows, perfect)["relative_mae_improvement"] == 1
    assert compare(perfect, rows)["relative_mae_reason"] == "ZeroReferenceMAE"
    with pytest.raises(ValueError, match="identical"):
        compare(rows, [replace(perfect[0], actual=11), perfect[1]])


def test_zero_actuals_and_invalid_observations_are_explicit():
    zero = row("a", "2020-12", 1, 0, 7)
    result = summarize([zero])
    assert result["wape_percent"] is result["bias_percent"] is None
    assert result["percentage_reason"] == "ZeroActualTotal"
    assert result["mape_reason"] == "ZeroActual"
    for invalid in (
        replace(zero, horizon=2),
        replace(zero, prediction=float("nan")),
        replace(zero, actual=-1),
    ):
        with pytest.raises(ValueError):
            summarize([invalid])
    with pytest.raises(ValueError, match="Duplicate"):
        summarize([zero, zero])
    with pytest.raises(ValueError, match="one experiment"):
        summarize([zero, replace(zero, entity="b", unit="units")])
    with pytest.raises(ValueError, match="every horizon"):
        diagnostics([row("a", "2021-01", 2, 2, 1)])


def test_fixed_horizon_reports_prefix_and_series_totals_without_masking_monthly_errors():
    rows = [
        row("a", "2020-12", 1, 10, 20),
        row("b", "2020-12", 1, 0, 0),
        row("a", "2021-01", 2, 20, 10),
        row("b", "2021-01", 2, 5, 5),
    ]
    result = fixed_horizon_metrics(rows)
    assert result["step"][1]["wape_percent"] == 100
    assert result["pooled_prefix"][2]["wape_percent"] == pytest.approx(2000 / 35)
    assert result["pooled_prefix"][2]["mape_reason"] == "ZeroActual"
    assert result["entity_cumulative"][2]["wape_percent"] == 0
    assert result["entity_cumulative"][2]["mape_percent"] == 0
    with pytest.raises(ValueError, match="cohort"):
        fixed_horizon_metrics(rows[:-1])
