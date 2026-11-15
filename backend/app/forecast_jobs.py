"""Persistent company revenue training and forecast jobs."""

import hashlib
import json
from datetime import date
from decimal import Decimal
from importlib.resources import files
from itertools import chain
from pathlib import Path
from uuid import UUID

from psycopg import sql
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.baseline_experiment import choose_baseline, evaluate
from app.baselines import Baseline, future_months
from app.model_series import Snapshot, covered_series, month_index
from app.monthly_sales import SeriesError, month_date, monthly_history
from app.run_queue import OWNED, Claim, Queue, complete_forecast

EXPERIMENT = json.loads(files("app").joinpath("experiment-v1.json").read_text(encoding="utf-8"))
RETURNED_HORIZON = EXPERIMENT["fiscal_year"]["returned_horizon"]


class ArtifactError(ValueError):
    pass


def enqueue_training(connection, dataset_id):
    row = connection.execute(
        """
        INSERT INTO training_run (dataset_id, scope, target, experiment_version, split)
        SELECT id, 'company', 'revenue', %s, %s FROM dataset WHERE id = %s
        RETURNING id, status
        """,
        (EXPERIMENT["version"], Jsonb(EXPERIMENT), dataset_id),
    ).fetchone()
    if row is None:
        raise SeriesError(404, "NotFound", "Dataset not found")
    return {"id": row[0], "status": row[1]}


def enqueue_forecast(connection, dataset_id, model_id, fiscal_start, max_horizon):
    try:
        start = month_date(fiscal_start)
    except SeriesError as error:
        raise SeriesError(400, "InvalidFiscalStart", str(error)) from error
    model = connection.execute(
        """
        SELECT m.dataset_id, m.scope, m.target, m.fit_end
        FROM model_version m JOIN training_run t ON m.training_run_id = t.id
        WHERE m.id = %s AND t.status = 'Completed'
        """,
        (model_id,),
    ).fetchone()
    if model is None:
        raise SeriesError(404, "MissingModel", "Model not found")
    if model[:3] != (dataset_id, "company", "revenue"):
        raise SeriesError(409, "IncompatibleModel", "Model does not match this dataset or scope")
    fit_end = model[3]
    gap = month_index(fiscal_start[:7]) - month_index(fit_end.isoformat()[:7]) - 1
    if start.month != EXPERIMENT["fiscal_year"]["start_month"] or gap < 0 or start.year == 9999:
        raise SeriesError(400, "InvalidFiscalStart", "Expected a December after the fit month")
    horizon = gap + RETURNED_HORIZON
    if horizon > max_horizon:
        raise SeriesError(
            400, "InvalidFiscalStart", f"Forecast exceeds the configured {max_horizon}-month limit"
        )
    row = connection.execute(
        """
        INSERT INTO forecast_run (
            dataset_id, model_id, scope, target, fit_end, fiscal_start, total_horizon
        ) VALUES (%s, %s, 'company', 'revenue', %s, %s, %s)
        RETURNING id, status
        """,
        (dataset_id, model_id, fit_end, start, horizon),
    ).fetchone()
    return {"id": row[0], "status": row[1]}


def read_run(connection, queue: Queue, run_id):
    with connection.cursor(row_factory=dict_row) as cursor:
        if queue is Queue.TRAINING:
            return cursor.execute(
                """
                SELECT id, dataset_id, scope, target, experiment_version, status, stage, reason,
                       error_code, created_at,
                       ARRAY(SELECT id FROM model_version WHERE training_run_id = training_run.id)
                           AS model_ids
                FROM training_run WHERE id = %s
                """,
                (run_id,),
            ).fetchone()
        run = cursor.execute(
            """
            SELECT id, dataset_id, model_id, scope, target, entity_id, fit_end, fiscal_start,
                   returned_horizon, total_horizon, status, reason, error_code, created_at,
                   provenance, 'GBP' AS currency FROM forecast_run WHERE id = %s
            """,
            (run_id,),
        ).fetchone()
        if run is not None:
            run["points"] = None
            if run["status"] == "Completed":
                run["points"] = cursor.execute(
                    """
                    SELECT target_month, value::text AS value FROM forecast_point
                    WHERE run_id = %s ORDER BY target_month
                    """,
                    (run_id,),
                ).fetchall()
        return run


def _publish_artifact(root: Path, claim: Claim, model: Baseline, validation: dict):
    root.mkdir(parents=True, exist_ok=True)
    filename = f"{claim.attempt_id}.json"
    predictions = f"{claim.attempt_id}.validation.json"
    staged_model = root / f".{claim.attempt_id}.model.tmp"
    staged_predictions = root / f".{claim.attempt_id}.validation.tmp"
    try:
        model.save(staged_model)
        digest = hashlib.sha256(staged_model.read_bytes()).hexdigest()
        staged_predictions.write_text(json.dumps(validation), encoding="utf-8")
        staged_model.replace(root / filename)
        staged_predictions.replace(root / predictions)
    finally:
        staged_model.unlink(missing_ok=True)
        staged_predictions.unlink(missing_ok=True)
    return filename, digest, predictions


def load_artifact(root: Path, filename, digest, algorithm, fit_end):
    try:
        if filename != f"{UUID(Path(filename).stem)}.json":
            raise ValueError("Invalid artifact filename")
        payload = (root / filename).read_bytes()
        if hashlib.sha256(payload).hexdigest() != digest:
            raise ValueError("Artifact checksum mismatch")
        model = Baseline.decode(payload)
        if model.algorithm != algorithm or model.fit_end != fit_end.isoformat()[:7]:
            raise ValueError("Artifact metadata mismatch")
        return model
    except (OSError, ValueError, TypeError, KeyError) as error:
        raise ArtifactError("Baseline artifact failed integrity verification") from error


def reconcile_artifacts(connection, root: Path):
    """Delete unreferenced files only after the owning attempt is terminal."""
    for path in chain(root.glob("*.json"), root.glob(".*.tmp")):
        try:
            attempt = UUID(path.name.lstrip(".").split(".", 1)[0])
            if path.name not in {
                f"{attempt}.json",
                f"{attempt}.validation.json",
                f".{attempt}.model.tmp",
                f".{attempt}.validation.tmp",
            }:
                continue
        except ValueError:
            continue
        unused = connection.execute(
            """
            SELECT EXISTS (
                SELECT 1 FROM training_run
                WHERE attempt_id = %s AND status IN ('Completed', 'Failed')
            ) AND NOT EXISTS (SELECT 1 FROM model_version WHERE artifact_path = %s)
              AND NOT EXISTS (SELECT 1 FROM evaluation WHERE predictions_path = %s)
            """,
            (attempt, path.name, path.name),
        ).fetchone()[0]
        if unused:
            path.unlink(missing_ok=True)


def train(connect, claim: Claim, root: Path):
    with connect() as connection:
        dataset_id, experiment = connection.execute(
            "SELECT dataset_id, split FROM training_run WHERE id = %s", (claim.run_id,)
        ).fetchone()
        start = month_date(experiment["development_fit"]["start"] + "-01")
        end = month_date(future_months(experiment["demo_fit"]["end"], 1)[0] + "-01")
        history = monthly_history(
            connection, dataset_id, "company", "revenue", None, False, start, end
        )
    points = history["points"]
    observations = {
        point["month"].isoformat()[:7]: int(Decimal(point["actual"]) * 10000)
        for point in points
        if point["actual"] is not None and Decimal(point["actual"]) > 0
    }
    complete = frozenset(
        point["month"].isoformat()[:7] for point in points if point["coverage"] == "complete"
    )
    snapshot = Snapshot(complete, frozenset(), {"company": {"company": observations}})
    validation = evaluate(snapshot, experiment, "validation")
    selected = choose_baseline(validation)
    fit = experiment["demo_fit"]
    training = covered_series(observations, complete, fit["start"], fit["end"])
    if len(training) != month_index(fit["end"]) - month_index(fit["start"]) + 1:
        raise ValueError("Final refit requires the entire complete-month window")
    model = Baseline.fit(selected, training)
    filename, digest, predictions = _publish_artifact(root, claim, model, validation)

    with connect() as connection:
        row = connection.execute(
            sql.SQL(
                "UPDATE training_run SET status = 'Completed', stage = 'Published' WHERE {} "
                "RETURNING id"
            ).format(OWNED),
            claim.owner,
        ).fetchone()
        if row is None:
            return False
        model_id = connection.execute(
            """
            INSERT INTO model_version (
                training_run_id, dataset_id, scope, target, algorithm, fit_start, fit_end,
                artifact_path, artifact_sha256, selection_reason
            ) VALUES (%s, %s, 'company', 'revenue', %s, %s, %s, %s, %s, 'validation_mae')
            RETURNING id
            """,
            (
                claim.run_id,
                dataset_id,
                selected,
                model.fit_start + "-01",
                model.fit_end + "-01",
                filename,
                digest,
            ),
        ).fetchone()[0]
        connection.execute(
            """
            INSERT INTO evaluation (model_id, partition, origin, horizon, metrics, predictions_path)
            VALUES (%s, 'validation', %s, %s, %s, %s)
            """,
            (
                model_id,
                experiment["development_fit"]["end"] + "-01",
                experiment["validation"]["horizon"],
                Jsonb({name: result["metrics"] for name, result in validation["results"].items()}),
                predictions,
            ),
        )
    return True


def forecast(connect, claim: Claim, root: Path):
    with connect() as connection:
        path, digest, algorithm, fit_end, fiscal_start, horizon = connection.execute(
            """
            SELECT m.artifact_path, m.artifact_sha256, m.algorithm,
                   f.fit_end, f.fiscal_start, f.total_horizon
            FROM forecast_run f JOIN model_version m ON m.id = f.model_id
            WHERE f.id = %s
            """,
            (claim.run_id,),
        ).fetchone()
    model = load_artifact(root, path, digest, algorithm, fit_end)
    months = future_months(model.fit_end, horizon)[-RETURNED_HORIZON:]
    values = model.forecast(horizon)[-RETURNED_HORIZON:]
    if months[0] + "-01" != fiscal_start.isoformat():
        raise ArtifactError("Forecast horizon does not match the fiscal window")
    points = {
        date.fromisoformat(month + "-01"): Decimal(units) / 10000
        for month, units in zip(months, values, strict=True)
    }
    with connect() as connection:
        return complete_forecast(
            connection,
            claim,
            points,
            provenance={"artifact_sha256": digest, "algorithm": algorithm},
        )
