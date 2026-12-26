# API işleri kuyruğa yazar. Worker eğitim ve tahmin aşamalarında dosya ile veritabanı kaydını eşler.
"""Persistent revenue training and forecast jobs."""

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

from app.automl import VERSION, AutoModel
from app.automl_store import train_automl
from app.baseline_experiment import choose_baseline, evaluate
from app.baselines import ALGORITHMS, Baseline, future_months
from app.experiment_contracts import contract_bytes, dataset_contract, fiscal_policy, load_contract
from app.experimental_artifact import decode_artifact
from app.forecast_promotion import passes_gate
from app.median_model import MEDIAN_12, MEDIAN_SCOPES, decode_median, fit_median
from app.model_series import Snapshot, covered_series, month_index
from app.monthly_sales import (
    SeriesError,
    month_date,
    monthly_eligibility,
    monthly_history,
    require_entity,
    validate_selection,
)
from app.run_queue import OWNED, Claim, Queue, complete_forecast

EXPERIMENT_BYTES = contract_bytes("1")
EXPERIMENT = load_contract("1")
F09_SELECTION = json.loads(files("app").joinpath("f09-selection.json").read_bytes())
F09_EVALUATION = json.loads(files("app").joinpath("f09-evaluation.json").read_bytes())


def _f09_records():
    records = {F09_SELECTION["identity"]["canonical_sha256"]: (F09_SELECTION, F09_EVALUATION)}
    original = json.loads(files("app").joinpath("f09-original-selection.json").read_bytes())
    evaluation = json.loads(files("app").joinpath("f09-original-evaluation.json").read_bytes())
    records[original["identity"]["canonical_sha256"]] = (original, evaluation)
    return records


# Keep pre-correction models tied to the evaluation of their own ledger.
F09_RECORDS = _f09_records()


class ArtifactError(ValueError):
    pass


def dataset_training_contract(connection, dataset_id, version):
    try:
        original = load_contract(version)
    except ValueError as error:
        raise SeriesError(422, "UnsupportedExperiment", str(error)) from error
    dataset = connection.execute(
        "SELECT canonical_sha256, coverage FROM dataset WHERE id = %s", (dataset_id,)
    ).fetchone()
    if dataset is None:
        raise SeriesError(404, "NotFound", "Dataset not found")
    try:
        adapted = dataset_contract(version, dataset[1])
        if dataset[0] in F09_RECORDS and adapted["demo_fit"] == original["demo_fit"]:
            return dataset[0], original
        return dataset[0], adapted
    except ValueError as error:
        raise SeriesError(422, "InsufficientHistory", str(error)) from error


# BÖLÜM | MODEL EĞİTİMİ
# Klasik deney için eğitim dönemlerini ve seçilen yöntemi kontrol eder.
# İşi veritabanına yazar, takip için kimliğini ve durumunu döndürür.
def enqueue_training(
    connection, dataset_id, scope, target, entity_id, method=None, *, experiment_version="1"
):
    validate_selection(scope, target, entity_id)
    dataset_hash, experiment = dataset_training_contract(connection, dataset_id, experiment_version)
    if method in (MEDIAN_12, "adaptive_median"):
        if scope not in MEDIAN_SCOPES or not locked_selection(
            dataset_hash, experiment, scope, target
        ):
            raise SeriesError(
                422,
                "ExperimentalMethodUnavailable",
                "12-month median requires the evaluated Online Retail II product or customer data",
            )
        experiment = {**experiment, "requested_method": method}
    if scope != "company":
        cutoff = month_date(experiment["eligibility"]["cohort_cutoff"] + "-01")
        eligibility = monthly_eligibility(connection, dataset_id, scope, target, entity_id, cutoff)
        if not eligibility["eligible"]:
            raise SeriesError(
                422, "InsufficientHistory", "Series is ineligible at the development cutoff"
            )
    row = connection.execute(
        """
        INSERT INTO training_run (dataset_id, scope, target, entity_id, experiment_version, split)
        SELECT id, %s, %s, %s, %s, %s FROM dataset WHERE id = %s
        RETURNING id, status
        """,
        (scope, target, entity_id, experiment["version"], Jsonb(experiment), dataset_id),
    ).fetchone()
    if row is None:
        raise SeriesError(404, "NotFound", "Dataset not found")
    return {"id": row[0], "status": row[1]}


# BÖLÜM | SATIŞ TAHMİNİ
# Modelin veri seti, kapsam, hedef ve seçilen kayıtla eşleşmesini kontrol eder.
# Başlangıç ayı ve tahmin süresi de uygunsa işi sıraya alır.
def enqueue_forecast(
    connection, dataset_id, model_id, fiscal_start, max_horizon, scope, target, entity_id
):
    validate_selection(scope, target, entity_id)
    try:
        start = month_date(fiscal_start)
    except SeriesError as error:
        raise SeriesError(400, "InvalidFiscalStart", str(error)) from error
    model = connection.execute(
        """
        SELECT m.dataset_id, m.scope, m.target, m.entity_id, m.fit_end,
               t.experiment_version, t.split
        FROM model_version m JOIN training_run t ON m.training_run_id = t.id
        WHERE m.id = %s AND t.status = 'Completed'
        """,
        (model_id,),
    ).fetchone()
    if model is None:
        raise SeriesError(404, "MissingModel", "Model not found")
    if model[:3] != (dataset_id, scope, target):
        raise SeriesError(409, "IncompatibleModel", "Model does not match dataset, scope or target")
    fit_end = model[4]
    if model[3] != entity_id:
        require_entity(connection, dataset_id, scope, entity_id)
        raise SeriesError(409, "IncompatibleModel", "Model does not match the requested entity")
    rolling = model[5] == VERSION
    if rolling and fiscal_start != future_months(fit_end.isoformat()[:7], 1)[0] + "-01":
        raise SeriesError(400, "InvalidFiscalStart", "AutoML için eğitimi izleyen ayı seçin.")
    try:
        fiscal = (
            {"start_month": start.month, "returned_horizon": 12}
            if rolling
            else fiscal_policy(model[5], model[6])
        )
    except ValueError as error:
        raise SeriesError(409, "IncompatibleModel", str(error)) from error
    gap = month_index(fiscal_start[:7]) - month_index(fit_end.isoformat()[:7]) - 1
    if start.month != fiscal["start_month"] or gap < 0 or (start.year == 9999 and not rolling):
        raise SeriesError(400, "InvalidFiscalStart", "Expected a December after the fit month")
    horizon = gap + fiscal["returned_horizon"]
    if horizon > max_horizon:
        raise SeriesError(
            400, "InvalidFiscalStart", f"Forecast exceeds the configured {max_horizon}-month limit"
        )
    row = connection.execute(
        """
        INSERT INTO forecast_run (
            dataset_id, model_id, scope, target, entity_id, fit_end, fiscal_start,
            total_horizon, rolling
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id, status
        """,
        (dataset_id, model_id, scope, target, entity_id, fit_end, start, horizon, rolling),
    ).fetchone()
    return {"id": row[0], "status": row[1]}


def read_run(connection, queue: Queue, run_id):
    with connection.cursor(row_factory=dict_row) as cursor:
        if queue is Queue.TRAINING:
            return cursor.execute(
                """
                SELECT id, dataset_id, scope, target, entity_id, experiment_version,
                       status, stage, reason, progress, forecast_id,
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
                   completed_at, provenance, 'GBP' AS currency FROM forecast_run WHERE id = %s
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


# Dosya özetini ve model biçimini denetle. Uyuşmayan bir sürümden tahmin üretme.
# BÖLÜM | MODEL DOSYASI
# Dosyanın SHA-256 özetini kayıtlı değerle karşılaştırır.
# Özet, algoritma veya eğitim bitişi uyuşmazsa modeli reddeder.
def load_artifact(
    root: Path, filename, digest, algorithm, fit_end, *, experimental_identity=None, automl=False
):
    try:
        if filename != f"{UUID(Path(filename).stem)}.json":
            raise ValueError("Invalid artifact filename")
        payload = (root / filename).read_bytes()
        if hashlib.sha256(payload).hexdigest() != digest:
            raise ValueError("Artifact checksum mismatch")
        if experimental_identity is not None:
            return decode_artifact(
                payload,
                expected_identity=experimental_identity,
                algorithm=algorithm,
                fit_end=fit_end.isoformat()[:7],
            )
        if automl:
            model = AutoModel.decode(payload)
        else:
            model = decode_median(payload) if algorithm == MEDIAN_12 else Baseline.decode(payload)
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


def locked_selection(dataset_hash, experiment, scope, target):
    if dataset_hash not in F09_RECORDS:
        return None
    selection, _ = F09_RECORDS[dataset_hash]
    identity = selection["identity"]
    if (
        target == "revenue"
        and experiment == EXPERIMENT
        and hashlib.sha256(EXPERIMENT_BYTES).hexdigest() == identity["experiment_sha256"]
    ):
        return selection["scopes"].get(scope)
    return None


def read_model_evaluation(connection, model_id):
    with connection.cursor(row_factory=dict_row) as cursor:
        model = cursor.execute(
            """
            SELECT m.id, m.dataset_id, m.scope, m.target, m.entity_id, m.algorithm,
                   m.selection_reason, m.fit_start, m.fit_end, t.experiment_version,
                   t.split, d.canonical_sha256, m.automl, m.active, m.experimental,
                   m.artifact_sha256, m.created_at
            FROM model_version m
            JOIN training_run t ON t.id = m.training_run_id
            JOIN dataset d ON d.id = m.dataset_id
            WHERE m.id = %s AND t.status = 'Completed'
            """,
            (model_id,),
        ).fetchone()
        if model is None:
            return None
        rows = cursor.execute(
            """
            SELECT partition, origin, horizon, metrics FROM evaluation
            WHERE model_id = %s ORDER BY origin, partition, horizon
            """,
            (model_id,),
        ).fetchall()
    experiment = model.pop("split")
    dataset_hash = model.pop("canonical_sha256")
    lock = locked_selection(dataset_hash, experiment, model["scope"], model["target"])
    pooled = None
    if (
        lock
        and model["algorithm"] == lock["method"]
        and model["selection_reason"] == lock["reason"]
    ):
        pooled = {
            "cutoff": experiment["eligibility"]["cohort_cutoff"],
            "selection": lock,
            "partitions": F09_RECORDS[dataset_hash][1][model["scope"]],
        }
    return {
        **model,
        "windows": {partition: experiment.get(partition) for partition in ("validation", "test")},
        "evaluations": [
            {
                **row,
                "evidence_kind": "development"
                if row["partition"] == "validation"
                else "historical",
                "unit": "GBP",
                "series_count": 1,
            }
            for row in rows
        ],
        "pooled": pooled,
    }


# İşin deney sürümüne göre eğitim yolunu seç. Kayıtla dosya arasındaki bağ sonraki tahminde
# doğrulanır.
# BÖLÜM | MODEL EĞİTİMİ
# Worker, deney sürümüne göre eğitim yolunu seçer.
# AutoML’de train_automl modeli ve ölçümleri kaydeder, ardından 12 aylık tahmini sıraya alır.
def train(connect, claim: Claim, root: Path):
    with connect() as connection:
        dataset_id, scope, target, entity_id, experiment, dataset_hash = connection.execute(
            """
            SELECT t.dataset_id, t.scope, t.target, t.entity_id, t.split, d.canonical_sha256
            FROM training_run t JOIN dataset d ON d.id = t.dataset_id
            WHERE t.id = %s
            """,
            (claim.run_id,),
        ).fetchone()
        if experiment.get("version") == VERSION:
            connection.commit()
            return train_automl(
                connect, claim, root, dataset_id, scope, entity_id, experiment, dataset_hash
            )
        start = month_date(experiment["development_fit"]["start"] + "-01")
        end = month_date(future_months(experiment["demo_fit"]["end"], 1)[0] + "-01")
        history = monthly_history(
            connection, dataset_id, scope, target, entity_id, False, start, end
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
    snapshot = Snapshot(complete, frozenset(), {scope: {entity_id or "company": observations}})
    requested = experiment.get("requested_method")
    algorithms = (
        (*ALGORITHMS, MEDIAN_12) if requested in (MEDIAN_12, "adaptive_median") else ALGORITHMS
    )
    validation = evaluate(
        snapshot, experiment, "validation", algorithms, scope=scope, entity_id=entity_id
    )
    locked = locked_selection(dataset_hash, experiment, scope, target)
    selected = requested or (locked["method"] if locked else choose_baseline(validation))
    selection_reason = "historical_median_preview" if requested == MEDIAN_12 else "validation_mae"
    if requested == "adaptive_median":
        reference = validation["results"]["seasonal_naive"]["metrics"]
        candidate = validation["results"][MEDIAN_12]["metrics"]
        selected = (
            MEDIAN_12
            if passes_gate(reference, candidate, experiment["selection"])
            else "seasonal_naive"
        )
        selection_reason = "entity_validation_gate"
    if locked:
        selection_reason = locked["reason"]
        validation["pooled_selection"] = {
            **locked,
            "validation_sha256": F09_RECORDS[dataset_hash][0]["validation_sha256"],
        }
    fit = experiment["demo_fit"]
    training = covered_series(observations, complete, fit["start"], fit["end"])
    if len(training) != month_index(fit["end"]) - month_index(fit["start"]) + 1:
        raise ValueError("Final refit requires the entire complete-month window")
    model = fit_median(training) if selected == MEDIAN_12 else Baseline.fit(selected, training)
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
                training_run_id, dataset_id, scope, target, entity_id, algorithm,
                fit_start, fit_end,
                artifact_path, artifact_sha256, selection_reason
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                claim.run_id,
                dataset_id,
                scope,
                target,
                entity_id,
                selected,
                model.fit_start + "-01",
                model.fit_end + "-01",
                filename,
                digest,
                selection_reason,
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


# Kayıtlı modeli yeniden aç. Üretilen aylık noktalar ancak iş hâlâ bu işçiye aitse yayımlanır.
# BÖLÜM | SATIŞ TAHMİNİ
# Kaydedilen modeli yükler ve model.forecast ile aylık değerleri üretir.
# İstenen dönemi ayırıp complete_forecast ile kaydeder.
def forecast(connect, claim: Claim, root: Path):
    with connect() as connection:
        row = connection.execute(
            """
            SELECT m.artifact_path, m.artifact_sha256, m.algorithm,
                   f.fit_end, f.fiscal_start, f.total_horizon, t.experiment_version, t.split
            FROM forecast_run f JOIN model_version m ON m.id = f.model_id
            JOIN training_run t ON t.id = m.training_run_id
            WHERE f.id = %s AND t.status = 'Completed'
                AND (m.dataset_id, m.scope, m.target, m.fit_end)
                    = (f.dataset_id, f.scope, f.target, f.fit_end)
                AND m.entity_id IS NOT DISTINCT FROM f.entity_id
                AND f.target = 'revenue'
            """,
            (claim.run_id,),
        ).fetchone()
    if row is None:
        raise ArtifactError("Forecast run and model are incompatible")
    path, digest, algorithm, fit_end, fiscal_start, horizon, version, split = row
    try:
        returned_horizon = (
            12 if version == VERSION else fiscal_policy(version, split)["returned_horizon"]
        )
    except ValueError as error:
        raise ArtifactError("Model experiment contract is incompatible") from error
    model = load_artifact(
        root,
        path,
        digest,
        algorithm,
        fit_end,
        automl=version == VERSION,
        experimental_identity=split.get("artifact_identity") if version == "2" else None,
    )
    months = future_months(model.fit_end, horizon)[-returned_horizon:]
    values = model.forecast(horizon)[-returned_horizon:]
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


def list_forecasts(connection, dataset_id, scope, target, offset, limit):
    if not 0 <= offset <= 2**63 - 1 or not 1 <= limit <= 100:
        raise SeriesError(400, "InvalidFilter", "Invalid forecast pagination")
    total, items = connection.execute(
        """
        WITH matches AS (
            SELECT id, dataset_id, model_id, scope, target, entity_id, fiscal_start, created_at
            FROM forecast_run
            WHERE status = 'Completed'
                AND (%s::uuid IS NULL OR dataset_id = %s)
                AND (%s::text IS NULL OR scope = %s)
                AND (%s::text IS NULL OR target = %s)
        ), page AS (
            SELECT * FROM matches ORDER BY created_at DESC, id LIMIT %s OFFSET %s
        )
        SELECT (SELECT count(*) FROM matches),
               COALESCE(jsonb_agg(to_jsonb(page) ORDER BY created_at DESC, id), '[]'::jsonb)
        FROM page
        """,
        (dataset_id, dataset_id, scope, scope, target, target, limit, offset),
    ).fetchone()
    return {"items": items, "offset": offset, "limit": limit, "total": total}
