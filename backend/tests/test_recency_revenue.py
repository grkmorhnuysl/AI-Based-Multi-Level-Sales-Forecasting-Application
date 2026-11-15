from datetime import date

import pytest

from app.daily_revenue_activity import activity_features
from app.recency_revenue import describe_history, make_predictions, score_periods, training_rows


def test_daily_features_exclude_sales_at_target_month_boundary():
    days = [date.fromisoformat(value).toordinal() for value in ("2020-02-24", "2020-03-01")]
    assert activity_features((days, [0, 100, 100000]), "2020-03", 100) == [
        6,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
    ]


def test_training_row_features_use_preceding_actuals_only():
    values = {f"2020-{month:02d}": month * 100 for month in range(1, 8)}
    features, outcome, weight = training_rows({"P": values})[0]
    expected, scale = describe_history([100, 200, 300, 400, 500, 600], "2020-07")
    assert features == pytest.approx(expected, nan_ok=True)
    assert outcome == 700 / scale and weight == scale / 10000
    quoted = make_predictions(
        {"P": values},
        "2020-08",
        lambda rows, inputs: {0.5: [2]},
    )
    assert quoted[0.5] == [800]


def test_calibration_selection_depends_only_on_initial_months():
    initial = {"model": [(100, 200), (100, 200)], "benchmark": [(80, 80), (120, 80)]}
    original = score_periods(
        {"selection": initial.copy(), "check": {"model": [(100, 200)], "benchmark": [(100, 80)]}},
        "product",
    )
    changed = score_periods(
        {"selection": initial.copy(), "check": {"model": [(500, 200)], "benchmark": [(500, 80)]}},
        "product",
    )
    assert original["selected"] == changed["selected"] == "model_calibrated"
    assert original["scales"] == changed["scales"]
    assert original["check"] != changed["check"]
