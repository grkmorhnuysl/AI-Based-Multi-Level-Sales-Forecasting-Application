from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from psycopg.errors import CheckViolation

from app.migrate import migrate
from app.run_queue import Queue, claim_next, complete_forecast, expire_runs, fail_run, heartbeat

LEASE = timedelta(minutes=1)


@pytest.fixture
def training(database):
    migrate(database)
    dataset, training = database.execute(
        """
        WITH snapshot AS (
            INSERT INTO dataset (
                canonical_sha256, schema_version, policy_version, currency,
                date_convention, source, coverage
            ) VALUES (repeat('a', 64), '1', 'positive-sales-gbp-v1', 'GBP',
                      'source-local-calendar-date', '{}', '{}') RETURNING id
        )
        INSERT INTO training_run (dataset_id, scope, target, experiment_version, split)
        SELECT id, 'company', 'revenue', '1', '{}' FROM snapshot
        RETURNING dataset_id, id
        """
    ).fetchone()
    return dataset, training


def test_two_workers_race_for_one_job(training, database, connect_to_test_schema):
    def claim(_):
        with connect_to_test_schema() as connection:
            return claim_next(connection, Queue.TRAINING, uuid4(), LEASE)

    with ThreadPoolExecutor(max_workers=2) as pool:
        claims = list(pool.map(claim, range(2)))
    owned = [claim for claim in claims if claim is not None]
    assert len(owned) == 1
    assert owned[0].run_id == training[1]
    assert database.execute("SELECT status FROM training_run").fetchone() == ("Processing",)


def test_expired_lease_cannot_renew_or_write(training, database):
    claim = claim_next(database, Queue.TRAINING, uuid4(), LEASE)
    assert claim.run_id == training[1]
    assert heartbeat(database, claim, LEASE)
    assert not heartbeat(database, replace(claim, attempt_id=uuid4()), LEASE)
    assert expire_runs(database, Queue.TRAINING) == 0
    database.execute("UPDATE training_run SET lease_expires_at = now() - interval '1 second'")
    assert not heartbeat(database, claim, LEASE)
    assert not fail_run(database, claim, "OldAttempt", "Stale owner")
    assert expire_runs(database, Queue.TRAINING) == 1
    assert database.execute("SELECT status, error_code FROM training_run").fetchone() == (
        "Failed",
        "LeaseExpired",
    )
    assert claim_next(database, Queue.TRAINING, uuid4(), LEASE) is None


def test_forecast_points_and_completion_are_atomic(training, database):
    dataset, origin = training
    model = database.execute(
        """
        INSERT INTO model_version (
            training_run_id, dataset_id, scope, target, algorithm, fit_start, fit_end,
            artifact_path, artifact_sha256, selection_reason
        ) VALUES (%s, %s, 'company', 'revenue', 'naive', '2009-12-01', '2011-11-01',
                  'example.json', repeat('b', 64), 'baseline') RETURNING id
        """,
        (origin, dataset),
    ).fetchone()[0]
    run = database.execute(
        """
        INSERT INTO forecast_run (
            model_id, dataset_id, scope, target, fit_end, fiscal_start, total_horizon
        ) VALUES (%s, %s, 'company', 'revenue', '2011-11-01', '2011-12-01', 12) RETURNING id
        """,
        (model, dataset),
    ).fetchone()[0]
    claim = claim_next(database, Queue.FORECAST, uuid4(), LEASE)
    assert claim.run_id == run
    points = {date(2011, 12, 1): Decimal("42.1234")}
    with pytest.raises(ValueError, match="twelve fiscal months"):
        complete_forecast(database, claim, points)
    points.update({date(2012, month, 1): Decimal("42.1234") for month in range(1, 12)})
    with pytest.raises(CheckViolation):
        complete_forecast(database, claim, {**points, date(2012, 11, 1): Decimal("-1")})
    assert database.execute("SELECT status FROM forecast_run").fetchone() == ("Processing",)
    assert database.execute("SELECT count(*) FROM forecast_point").fetchone() == (0,)
    assert not complete_forecast(database, replace(claim, attempt_id=uuid4()), points)
    assert complete_forecast(database, claim, points)
    assert not complete_forecast(database, claim, points)
    assert database.execute("SELECT status FROM forecast_run").fetchone() == ("Completed",)
    assert database.execute("SELECT count(*) FROM forecast_point").fetchone() == (12,)
