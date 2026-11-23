from app.forecast_monitoring import SavedPoint, monitor


def test_monitoring_revision_and_missing_month_keep_forecast_immutable():
    points = (SavedPoint("old", "2024-02", 80), SavedPoint("old", "2024-03", 80))
    options = dict(
        run_id="demo",
        origin="2024-01",
        scope="product",
        unit="GBP",
        complete_months={"2024-02"},
        closed_through="2024-03",
        max_wape=10,
        max_absolute_bias=10,
        max_new_series_percent=20,
    )
    first = monitor(
        points, actuals={"2024-02": {"old": 100, "new": 30}}, snapshot_sha256="a" * 64, **options
    )
    later = monitor(points, actuals={"2024-02": {"old": 80}}, snapshot_sha256="b" * 64, **options)
    assert {review["kind"] for review in first["reviews"]} == {
        "wape",
        "bias",
        "uncovered_series_share",
        "missing_complete_month",
    }
    assert later["metrics"]["mae"] == 0
    assert later["reviews"] == [{"kind": "missing_complete_month", "month": "2024-03"}]
    assert first["snapshot_sha256"] != later["snapshot_sha256"]
    assert points[0].prediction == 80


def test_monitoring_accepts_original_saved_forecast_api_export():
    from app.monitor_report import saved_run_points

    points, identity = saved_run_points(
        {
            "id": "saved",
            "status": "Completed",
            "target": "revenue",
            "scope": "company",
            "entity_id": None,
            "fit_end": "2024-01-01",
            "currency": "GBP",
            "points": [{"target_month": "2024-02-01", "value": "80.0000"}],
        }
    )
    assert points == [SavedPoint("company", "2024-02", 80)]
    assert identity == {"run_id": "saved", "origin": "2024-01", "scope": "company", "unit": "GBP"}
