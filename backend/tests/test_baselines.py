import json
from math import sqrt
from pathlib import Path

import pytest

from app.baseline_experiment import choose_baseline, evaluate
from app.baselines import Baseline, future_months, metrics
from app.model_series import Snapshot, indexed_month, month_index
from app.seasonal_shrinkage import evaluate_scope

EXPERIMENT = json.loads(
    (Path(__file__).resolve().parents[2] / "docs/contracts/experiment-v1.json").read_text()
)


def test_twelve_point_forecast_recursive_gap_and_reload(tmp_path):
    months = future_months("2019-12", 12)
    series = dict(zip(months, range(1, 13), strict=True))
    seasonal = Baseline.fit("seasonal_naive", series)
    artifact = tmp_path / "seasonal.json"
    seasonal.save(artifact)
    assert Baseline.load(artifact) == seasonal
    assert seasonal.forecast(12) == list(range(1, 13))
    assert seasonal.forecast(26)[14:] == list(range(3, 13)) + [1, 2]
    assert Baseline.fit("naive", series).forecast(12) == [12] * 12
    with pytest.raises(ValueError, match="consecutive"):
        Baseline.fit("naive", {months[0]: 1, months[2]: 2})


def test_metrics_use_matching_observations_and_zero_explanation():
    result = metrics([0, 20000], [10000, 40000])
    assert result["mae_gbp"] == 1.5
    assert result["rmse_gbp"] == pytest.approx(sqrt(2.5))
    assert result["mape_percent"] is None
    assert result["mape_reason"] == "ZeroActual"
    assert metrics([10000, 20000], [20000, 10000])["mape_percent"] == 75


def test_validation_never_feeds_scoring_actuals_back_and_uses_fixed_partitions():
    start = month_index("2009-12")
    full = {indexed_month(start + offset): 10000 for offset in range(25)}
    complete = frozenset(list(full)[:-1])
    original = Snapshot(complete, frozenset({"2011-12"}), {"company": {"company": full}})
    changed = Snapshot(
        complete,
        original.partial,
        {"company": {"company": {**full, "2010-12": 1000000, "2011-12": 1000000}}},
    )
    validation = evaluate(original, EXPERIMENT, "validation")
    altered = evaluate(changed, EXPERIMENT, "validation")
    assert choose_baseline(validation) == "seasonal_naive"
    for name in validation["results"]:
        first = validation["results"][name]["predictions"]
        second = altered["results"][name]["predictions"]
        assert [row["prediction_units"] for row in first] == [
            row["prediction_units"] for row in second
        ]
        assert [row["target_month"] for row in first] == future_months("2010-11", 6)
        assert first[0]["actual_units"] != second[0]["actual_units"]
    test = evaluate(original, EXPERIMENT, "test", ("seasonal_naive",))
    predictions = test["results"]["seasonal_naive"]["predictions"]
    assert predictions[0]["origin"] == "2011-05"
    assert predictions[-1]["target_month"] == "2011-11"
    assert len(predictions) == 6


def test_validation_rejects_partial_scoring_window():
    months = future_months("2009-11", 24)
    missing = "2011-03"
    actuals = dict.fromkeys(months, 10000)
    complete = frozenset(month for month in months if month != missing)
    snapshot = Snapshot(complete, frozenset({missing}), {"company": {"company": actuals}})
    with pytest.raises(ValueError, match="entire complete-month window"):
        evaluate(snapshot, EXPERIMENT, "validation")


def test_shrinkage_selection_never_uses_control_actuals():
    months = future_months("2009-11", 18)
    actuals = dict(zip(months, [10000 * (index % 12 + 1) for index in range(18)], strict=True))
    complete = frozenset(months)
    original = Snapshot(complete, frozenset(), {"company": {"company": actuals}})
    changed = Snapshot(
        complete, frozenset(), {"company": {"company": {**actuals, months[-1]: 1_000_000}}}
    )
    first = evaluate_scope(original, EXPERIMENT, "company")
    second = evaluate_scope(changed, EXPERIMENT, "company")
    assert first["selection"] == second["selection"]
    assert first["selected"] == second["selected"] == "seasonal_naive"
    assert first["control"] != second["control"]
