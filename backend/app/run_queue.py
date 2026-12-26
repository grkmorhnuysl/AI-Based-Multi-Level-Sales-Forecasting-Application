# Worker PostgreSQL üzerinden süreli iş hakkı alır. Süresi dolmuş bir işçinin geç sonuç
# yazmasını önler.
"""Atomically claim run rows and fence writes by the active attempt lease."""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from psycopg import Connection, sql
from psycopg.pq import TransactionStatus
from psycopg.types.json import Jsonb

from app.model_series import indexed_month, month_index


class Queue(StrEnum):
    TRAINING = "training_run"
    FORECAST = "forecast_run"


@dataclass(frozen=True)
class Claim:
    queue: Queue
    run_id: UUID
    attempt_id: UUID
    worker_id: UUID

    @property
    def owner(self):
        return self.run_id, self.attempt_id, self.worker_id


OWNED = sql.SQL(
    """
    id = %s AND attempt_id = %s AND worker_id = %s AND status = 'Processing'
    AND lease_expires_at > clock_timestamp()
    """
)


# İki işçinin aynı işi almasını satır kilidiyle önle.
# BÖLÜM | İŞ KUYRUĞU
# Bekleyen en eski uygun işi seçer.
# SKIP LOCKED başka bir worker’ın kilitlediği satırı atlayarak aynı işin iki kez alınmasını önler.
def claim_next(connection: Connection, queue: Queue, worker_id: UUID, lease: timedelta):
    if connection.info.transaction_status != TransactionStatus.IDLE:
        raise ValueError(
            "Claim requires an idle connection so the row lock is released immediately"
        )
    if lease <= timedelta(0):
        raise ValueError("Lease duration must be positive")
    with connection.transaction():
        row = connection.execute(
            sql.SQL(
                """
                WITH next_run AS (
                    SELECT id FROM {table} WHERE status = 'Pending'
                    ORDER BY created_at, id
                    LIMIT 1 FOR UPDATE SKIP LOCKED
                )
                UPDATE {table} AS job
                SET status = 'Processing', attempt_id = gen_random_uuid(), worker_id = %s,
                    claimed_at = statement_timestamp(), heartbeat_at = statement_timestamp(),
                    lease_expires_at = statement_timestamp() + %s
                FROM next_run WHERE job.id = next_run.id
                RETURNING job.id, job.attempt_id
                """
            ).format(table=sql.Identifier(queue.value)),
            (worker_id, lease),
        ).fetchone()
    return None if row is None else Claim(queue, *row, worker_id)


def heartbeat(connection: Connection, claim: Claim, lease: timedelta) -> bool:
    if lease <= timedelta(0):
        raise ValueError("Lease duration must be positive")
    with connection.transaction():
        return (
            connection.execute(
                sql.SQL(
                    """
                UPDATE {} SET heartbeat_at = clock_timestamp(),
                    lease_expires_at = clock_timestamp() + %s WHERE {}
                """
                ).format(sql.Identifier(claim.queue.value), OWNED),
                (lease, *claim.owner),
            ).rowcount
            == 1
        )


def fail_run(connection: Connection, claim: Claim, code: str, reason: str) -> bool:
    with connection.transaction():
        return (
            connection.execute(
                sql.SQL(
                    "UPDATE {} SET status = 'Failed', error_code = %s, reason = %s WHERE {}"
                ).format(sql.Identifier(claim.queue.value), OWNED),
                (code, reason, *claim.owner),
            ).rowcount
            == 1
        )


def expire_runs(connection: Connection, queue: Queue) -> int:
    with connection.transaction():
        if queue is Queue.TRAINING:
            # A new claim gets a fresh attempt UUID. All writes remain lease-fenced.
            connection.execute("""
                UPDATE training_run SET status='Pending', retries=retries+1, stage='Resuming'
                WHERE experiment_version='automl-v1' AND retries<2 AND status='Processing'
                AND lease_expires_at <= clock_timestamp()
            """)
        return connection.execute(
            sql.SQL(
                """
                UPDATE {} SET status = 'Failed', error_code = 'LeaseExpired',
                    reason = 'Worker lease expired before the run completed'
                WHERE status = 'Processing'
                  AND (lease_expires_at IS NULL OR lease_expires_at <= clock_timestamp())
                """
            ).format(sql.Identifier(queue.value))
        ).rowcount


# Noktalar ve tamamlanma durumu aynı işlemde yazılır.
# BÖLÜM | TAHMİN KAYDI
# İşin hâlâ bu worker’a ait olduğunu kontrol eder.
# Aylık değerleri ve tamamlandı bilgisini tek işlemde kaydederek yarım kayıt oluşmasını önler.
def complete_forecast(
    connection: Connection,
    claim: Claim,
    points: dict[date, Decimal],
    *,
    provenance: dict | None = None,
) -> bool:
    if claim.queue is not Queue.FORECAST:
        raise ValueError("Expected a forecast claim")
    with connection.transaction():
        owned = connection.execute(
            sql.SQL(
                "UPDATE forecast_run SET status = 'Completed', provenance = %s, "
                "completed_at = clock_timestamp() "
                "WHERE {} RETURNING fiscal_start"
            ).format(OWNED),
            (Jsonb(provenance) if provenance is not None else None, *claim.owner),
        ).fetchone()
        if owned is None:
            return False
        start = month_index(owned[0].isoformat()[:7])
        fiscal_months = {
            date.fromisoformat(indexed_month(index) + "-01") for index in range(start, start + 12)
        }
        if points.keys() != fiscal_months:
            raise ValueError("Expected exactly the twelve fiscal months")
        with connection.cursor() as cursor:
            cursor.executemany(
                "INSERT INTO forecast_point (run_id, target_month, value) VALUES (%s, %s, %s)",
                [(claim.run_id, month, value) for month, value in sorted(points.items())],
            )
    return True
