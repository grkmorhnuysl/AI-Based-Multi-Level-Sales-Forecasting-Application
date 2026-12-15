from datetime import date

from app.day21_revenue import METHOD, TEMPO_METHOD, predict
from tests.test_monthly_sales import seed


def test_forecast_keeps_realized_sales_and_excludes_future_and_other_products():
    month = date(2011, 11, 1)
    baseline = {"A": 300_000, "B": 300_000}
    history = [(date(2011, 11, 7), "A", 100_000), (date(2011, 11, 21), "B", 20_000)]
    forecast = predict(month, baseline, history)
    assert forecast == predict(
        month,
        baseline,
        [*history, (date(2011, 11, 22), "A", 9_990_000), (month, "C", 9_990_000)],
    )
    assert [row["observed_units"] for row in forecast] == [100_000, 20_000]
    assert all(
        row["forecast_units"] == row["observed_units"] + row["remaining_forecast_units"]
        and row["remaining_forecast_units"] > 0
        for row in forecast
    )


def test_tempo_changes_remaining_budget_without_using_future_sales():
    month = date(2011, 11, 1)
    days = [(date(2011, 11, day), "A", 1_000_000) for day in range(1, 22)]
    higher = [(day, product, value * 2) for day, product, value in days]
    baseline = {"A": 30_000_000}
    assert (
        predict(month, baseline, days, method=METHOD)[0]["remaining_forecast_units"]
        == (predict(month, baseline, higher, method=METHOD)[0]["remaining_forecast_units"])
    )
    result = predict(month, baseline, higher, method=TEMPO_METHOD)
    assert (
        result[0]["remaining_forecast_units"]
        > (predict(month, baseline, days, method=TEMPO_METHOD)[0]["remaining_forecast_units"])
    )
    assert result == predict(
        month, baseline, [*higher, (date(2011, 11, 22), "A", 50_000_000)], method=TEMPO_METHOD
    )


def submit(client, dataset, baseline):
    return client.post(
        f"/api/v1/datasets/{dataset}/day21-revenue",
        data={"month": "2020-12", "complete_through": "2020-12-21"},
        files={"baseline": ("baseline.csv", baseline, "text/csv")},
    )


def test_sales_coverage_requires_manifest_and_can_include_sale_free_days(client, database):
    history = ["2020-09", "2020-10", "2020-11"]
    rows = [("2020-12-05", "A", None, None, 1, "1", "1")]
    raw = "month,product,forecast_units\n2020-12,A,10000\n"
    incomplete = seed(database, rows, history, ["2020-12"])
    assert submit(client, incomplete, raw).json()["error"]["code"] == "IncompleteSales"
    assert "2020-12" not in client.get(f"/api/v1/datasets/{incomplete}").json()["day21_months"]

    covered = seed(database, rows, history, ["2020-12"], {"2020-12": "2020-12-21"})
    result = submit(client, covered, raw)
    assert result.status_code == 200
    assert result.json()["verified_sales_through"] == "2020-12-21"
    assert result.json()["products"][0]["observed_units"] == 10000
    assert "2020-12" in client.get(f"/api/v1/datasets/{covered}").json()["day21_months"]


def test_metrics_require_matching_pre_month_runs_and_show_product_coverage(client, database):
    source = {"series_source_id": "test-retailer"}
    past = seed(database, [], ["2020-11"], source=source)
    rows = [
        ("2020-12-05", "A", None, None, 1, "1", "1"),
        ("2020-12-06", "B", None, None, 1, "2", "2"),
        ("2020-12-22", "A", None, None, 1, "3", "3"),
    ]
    dataset = seed(database, rows, ["2020-09", "2020-10", "2020-11", "2020-12"], source=source)
    training = database.execute(
        """INSERT INTO training_run (
            dataset_id, scope, target, entity_id, experiment_version, split)
        VALUES (%s, 'product', 'revenue', 'A', '1', '{}') RETURNING id""",
        (past,),
    ).fetchone()[0]
    model = database.execute(
        """INSERT INTO model_version (training_run_id, dataset_id, scope, target, entity_id,
            algorithm, fit_start, fit_end, artifact_path, artifact_sha256, selection_reason)
        VALUES (%s, %s, 'product', 'revenue', 'A', 'naive', '2019-12-01', '2020-11-01',
                'artifact', repeat('a', 64), 'validation') RETURNING id""",
        (training, past),
    ).fetchone()[0]
    run = database.execute(
        """INSERT INTO forecast_run (dataset_id, model_id, scope, target, entity_id,
            fit_end, fiscal_start, total_horizon, status, created_at, completed_at)
        VALUES (%s, %s, 'product', 'revenue', 'A', '2020-11-01', '2020-12-01', 12, 'Completed',
                '2020-11-30 10:00+00', '2020-11-30 11:00+00') RETURNING id""",
        (past, model),
    ).fetchone()[0]
    database.execute(
        "INSERT INTO forecast_point (run_id, target_month, value) VALUES (%s, '2020-12-01', 4)",
        (run,),
    )
    plain = submit(client, dataset, "month,product,forecast_units\n2020-12,A,40000\n").json()
    assert plain["metrics"] is None
    assert plain["products"][0]["actual_units"] == 40000

    header = "month,product,forecast_units,forecast_run_id\n"
    result = submit(client, dataset, header + f"2020-12,A,40000,{run}\n").json()
    assert result["baseline_status"] == "verified"
    assert result["coverage"] == {
        "forecast_products": 1,
        "observed_products": 2,
        "observed_products_in_forecast": 1,
        "dataset_observed_units": 30000,
        "forecast_observed_units": 10000,
        "evaluated_products": 1,
        "evaluation_actual_units": 40000,
    }
    assert result["metrics"]["wape_percent"] is not None
    assert (
        submit(client, dataset, header + f"2020-12,A,40001,{run}\n").json()["error"]["code"]
        == "UnverifiedBaseline"
    )
    database.execute(
        "UPDATE forecast_run SET completed_at = '2020-12-01 00:00+00' WHERE id = %s", (run,)
    )
    assert (
        submit(client, dataset, header + f"2020-12,A,40000,{run}\n").json()["error"]["code"]
        == "UnverifiedBaseline"
    )


def test_early_tempo_stops_at_day_17():
    from app.day21_revenue import EARLY_METHOD

    month = date(2011, 11, 1)
    baseline = {"A": 500000}
    sales = [(month.replace(day=17), "A", 100000)]
    rows = predict(month, baseline, sales, method=EARLY_METHOD)
    assert rows[0]["observed_units"] == 100000
    assert rows[0]["remaining_forecast_units"] > 0
    sales.append((month.replace(day=18), "A", 9999999))
    assert predict(month, baseline, sales, method=EARLY_METHOD) == rows
    assert predict(month, baseline, sales)[0]["observed_units"] == 10099999


def test_daily_update_ignores_future_and_does_not_restart_after_holiday_closure():
    from app.day21_revenue import DAILY_METHOD

    month = date(2011, 12, 1)
    baseline = {"A": 400000}
    sales = [(date(2010, 12, d), "A", 10000) for d in range(1, 24)]
    sales.extend((month.replace(day=d), "A", 10000) for d in range(1, 24))
    before = predict(month, baseline, sales, method=DAILY_METHOD, cutoff_day=15)
    assert before[0]["observed_units"] == 150000
    assert before[0]["remaining_forecast_units"] > 0
    after = predict(month, baseline, sales, method=DAILY_METHOD, cutoff_day=24)
    assert after[0]["forecast_units"] == 230000
    sales.append((month.replace(day=25), "A", 50000))
    assert predict(month, baseline, sales, method=DAILY_METHOD, cutoff_day=24) == after
    assert (
        predict(month, baseline, sales, method=DAILY_METHOD, cutoff_day=25)[0][
            "remaining_forecast_units"
        ]
        > 0
    )
