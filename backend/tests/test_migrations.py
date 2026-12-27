"""Run migration checks against the disposable PostgreSQL test service."""

from importlib.resources import files

import pytest
from psycopg.errors import CheckViolation, ForeignKeyViolation, UniqueViolation

from app.migrate import migrate


def insert_dataset(connection):
    return connection.execute(
        """
        INSERT INTO dataset (
            canonical_sha256, schema_version, policy_version, currency,
            date_convention, source, coverage
        ) VALUES (repeat('a', 64), '1', 'positive-sales-gbp-v1', 'GBP', 'source_local', '{}', '{}')
        RETURNING id
        """
    ).fetchone()[0]


def test_empty_install_and_snapshot_constraints(database):
    assert migrate(database) == [
        "001_dataset.sql",
        "002_model_runs.sql",
        "003_import_idempotency.sql",
        "004_run_leases.sql",
        "005_model_entities.sql",
        "006_forecast_completed_at.sql",
        "007_automl.sql",
        "008_workspace.sql",
    ]
    assert migrate(database) == []

    dataset_id = insert_dataset(database)
    with pytest.raises(UniqueViolation):
        insert_dataset(database)
    with pytest.raises(CheckViolation, match="snapshots are immutable"):
        database.execute(
            "UPDATE dataset SET policy_version = 'changed' WHERE id = %s", (dataset_id,)
        )

    insert_sale = """
        INSERT INTO sale (
            dataset_id, sale_date, invoice_no, product_id, quantity, unit_price,
            revenue, source_sheet, source_row
        ) VALUES (%s, '2009-12-01', '101', '0012', 3, 0.1234, %s, 'Sheet', %s)
    """
    database.execute(insert_sale, (dataset_id, "0.3702", 2))
    database.execute(insert_sale, (dataset_id, "0.3702", 3))
    with pytest.raises(UniqueViolation):
        database.execute(insert_sale, (dataset_id, "0.3702", 3))
    with pytest.raises(CheckViolation):
        database.execute(insert_sale, (dataset_id, "0.3703", 4))


def test_upgrade_preserves_existing_dataset(database):
    baseline = (
        files("app").joinpath("migrations", "001_dataset.sql").read_text(encoding="utf-8-sig")
    )
    database.execute(baseline)
    database.execute("CREATE TABLE schema_migration (name text PRIMARY KEY)")
    database.execute("INSERT INTO schema_migration VALUES ('001_dataset.sql')")
    dataset_id = insert_dataset(database)

    assert migrate(database) == [
        "002_model_runs.sql",
        "003_import_idempotency.sql",
        "004_run_leases.sql",
        "005_model_entities.sql",
        "006_forecast_completed_at.sql",
        "007_automl.sql",
        "008_workspace.sql",
    ]
    assert database.execute("SELECT id FROM dataset").fetchone() == (dataset_id,)
    assert (
        database.execute("SELECT to_regclass('forecast_point')").fetchone()[0] == "forecast_point"
    )


def test_forecast_run_rejects_incompatible_model(database):
    migrate(database)
    dataset_id = insert_dataset(database)
    training_id = database.execute(
        """
        INSERT INTO training_run (dataset_id, scope, target, experiment_version, split)
        VALUES (%s, 'company', 'revenue', '1', '{}') RETURNING id
        """,
        (dataset_id,),
    ).fetchone()[0]
    model_id = database.execute(
        """
        INSERT INTO model_version (
            training_run_id, dataset_id, scope, target, algorithm, fit_start,
            fit_end, artifact_path, artifact_sha256, selection_reason
        ) VALUES (
            %s, %s, 'company', 'revenue', 'naive', '2009-12-01', '2011-11-01',
            'model.json', repeat('b', 64), 'baseline'
        ) RETURNING id
        """,
        (training_id, dataset_id),
    ).fetchone()[0]
    insert_run = """
        INSERT INTO forecast_run (
            model_id, dataset_id, scope, target, fit_end, fiscal_start, total_horizon
        ) VALUES (%s, %s, 'company', %s, '2011-11-01', '2011-12-01', %s) RETURNING id
    """
    with pytest.raises(ForeignKeyViolation):
        database.execute(insert_run, (model_id, dataset_id, "quantity", 12))
    with pytest.raises(CheckViolation):
        database.execute(insert_run, (model_id, dataset_id, "revenue", 13))
    run_id = database.execute(insert_run, (model_id, dataset_id, "revenue", 12)).fetchone()[0]
    point = "INSERT INTO forecast_point (run_id, target_month, value) VALUES (%s, '2011-12-01', 0)"
    database.execute(point, (run_id,))
    with pytest.raises(UniqueViolation):
        database.execute(point, (run_id,))
