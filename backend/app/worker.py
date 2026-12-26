# Compose worker süreci. run_queue ile iş alır, forecast_jobs ile yürütür ve işlem sürerken kira
# süresini yeniler.
import logging
import os
import signal
from datetime import timedelta
from functools import partial
from pathlib import Path
from threading import Event, Thread
from time import monotonic
from uuid import uuid4

import psycopg

from app.config import Settings
from app.forecast_jobs import ArtifactError, forecast, reconcile_artifacts, train
from app.observability import configure_logging
from app.run_queue import Queue, claim_next, expire_runs, fail_run, heartbeat

LEASE = timedelta(seconds=60)
HEARTBEAT_SECONDS = 15
logger = logging.getLogger("app.worker")


def _renew(connect, claim, stopped):
    while not stopped.wait(HEARTBEAT_SECONDS):
        try:
            with connect() as connection:
                if not heartbeat(connection, claim, LEASE):
                    return
        except psycopg.Error:
            logger.warning(
                "worker_heartbeat_failed", extra={"context": {"run_id": str(claim.run_id)}}
            )


# BÖLÜM | ARKA PLAN İŞLERİ
# Önce tahmin, iş yoksa eğitim kuyruğunu kontrol eder.
# Aldığı işi forecast_jobs.py içindeki forecast veya train ile API’den bağımsız yürütür.
def process_once(connect, worker_id, root: Path) -> bool:
    with connect() as connection:
        for queue in Queue:
            expire_runs(connection, queue)
        claim = claim_next(connection, Queue.FORECAST, worker_id, LEASE)
        if claim is None:
            claim = claim_next(connection, Queue.TRAINING, worker_id, LEASE)
    if claim is None:
        return False

    stopped = Event()
    renewal = Thread(target=_renew, args=(connect, claim, stopped), daemon=True)
    renewal.start()
    try:
        if claim.queue is Queue.TRAINING:
            train(connect, claim, root)
        else:
            forecast(connect, claim, root)
    except Exception as error:
        if isinstance(error, ArtifactError):
            code, reason = "ArtifactIntegrityFailure", "Model artifact failed verification"
        elif isinstance(error, ValueError):
            code, reason = "InsufficientHistory", "Cannot run the configured monthly experiment"
        elif isinstance(error, psycopg.Error):
            code, reason = "StorageFailure", "Run result could not be stored"
        else:
            code, reason = "WorkerFailure", "Unexpected worker failure"
        logger.warning(
            "worker_attempt_failed",
            extra={"context": {"run_id": str(claim.run_id), "code": code}},
        )
        with connect() as connection:
            fail_run(connection, claim, code, reason)
    finally:
        stopped.set()
        renewal.join()
    return True


# BÖLÜM | WORKER BAŞLANGICI
# Worker’a benzersiz kimlik verir ve process_once ile kuyruğu tarar.
# İş bulamazsa iki saniye bekleyerek gereksiz sorguları azaltır.
def main() -> None:
    stopped = Event()

    def stop(_signum, _frame):
        stopped.set()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    settings = Settings.from_environment()
    configure_logging(settings.log_level)
    connect = partial(
        psycopg.connect,
        host=settings.db_host,
        port=settings.db_port,
        dbname=settings.db_name,
        user=settings.db_user,
        password=settings.db_password,
        connect_timeout=2,
    )
    root = Path(os.environ.get("MODEL_ARTIFACT_DIR", "artifacts/models"))
    worker_id = uuid4()
    next_cleanup = 0.0
    logger.info("worker_started")
    while not stopped.is_set():
        try:
            if monotonic() >= next_cleanup:
                with connect() as connection:
                    reconcile_artifacts(connection, root)
                next_cleanup = monotonic() + 60
            if process_once(connect, worker_id, root):
                continue
        except (OSError, psycopg.Error):
            logger.warning("worker_poll_failed")
        stopped.wait(2)


if __name__ == "__main__":
    main()
