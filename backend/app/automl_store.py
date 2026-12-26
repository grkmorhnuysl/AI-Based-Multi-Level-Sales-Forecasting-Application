# API ile AutoML arasındaki PostgreSQL katmanı. Profil, eğitim işi, dosya bütünlüğü ve etkin
# sürüm burada yönetilir.
"""Transactional, single-series AutoML publication and deployment."""

import hashlib
import os
import platform
from decimal import Decimal
from importlib.metadata import distributions
from importlib.resources import files
from pathlib import Path
from time import perf_counter

from psycopg import sql
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app import automl
from app.baselines import future_months
from app.monthly_sales import SeriesError, month_date, monthly_history, validate_selection
from app.run_queue import OWNED

VERSION = automl.VERSION
# Normalize Windows checkouts so the same source has the same training identity.
IMPLEMENTATION = {
    name: hashlib.sha256(
        files("app").joinpath(name).read_text(encoding="utf-8").encode()
    ).hexdigest()
    for name in ("automl.py", "automl_estimators.py", "automl_store.py", "baselines.py")
}


def dataset_summary(db, dataset_id):
    source = db.execute(
        "SELECT source->>'series_source_id' FROM dataset WHERE id=%s", (dataset_id,)
    ).fetchone()
    if not source:
        raise SeriesError(404, "NotFound", "Dataset not found")
    if any(key in (source[0] or "").lower().replace("_", "-") for key in ("iowa", "uk-mmo")):
        raise SeriesError(409, "ClosedPeriod", "Kapalı araştırma verisi AutoML dışında tutuldu.")
    saved = db.execute(
        "SELECT summary FROM automl_profile WHERE dataset_id=%s", (dataset_id,)
    ).fetchone()
    if saved:
        return saved[0]
    with db.cursor(row_factory=dict_row) as cursor:
        summary = cursor.execute(
            """
            SELECT min(sale_date)::text AS sale_start, max(sale_date)::text AS sale_end,
                count(DISTINCT product_id) AS products, count(DISTINCT country) AS countries,
                count(DISTINCT customer_id) AS customers,
                avg((customer_id IS NULL)::integer)::float AS missing_customer_rate,
                avg((country IS NULL)::integer)::float AS missing_country_rate,
                (SELECT count(*) FROM (
                    SELECT product_id FROM sale WHERE dataset_id=%s
                    GROUP BY product_id HAVING min(unit_price) <> max(unit_price)
                ) changed) AS products_with_price_changes
            FROM sale WHERE dataset_id=%s
            """,
            (dataset_id, dataset_id),
        ).fetchone()
    coverage = db.execute("SELECT coverage FROM dataset WHERE id=%s", (dataset_id,)).fetchone()
    if not coverage:
        raise SeriesError(404, "NotFound", "Dataset not found")
    for key in ("complete_months", "partial_months", "unknown_months"):
        summary[key] = sorted(coverage[0].get(key, []))
    # Canonical positive sales exclude cancellations and returns before import.
    summary.update(returns=None, negative_sales=None)
    db.execute(
        "INSERT INTO automl_profile VALUES (%s,%s) ON CONFLICT DO NOTHING",
        (dataset_id, Jsonb(summary)),
    )
    return summary


# Kapsam ve kimlikten tek seri oluştur. Eğitim ve önizlemede aynı girdiyi kullan.
def inputs(db, dataset_id, scope, entity):
    validate_selection(scope, "revenue", entity)
    summary = dataset_summary(db, dataset_id)
    months = summary["complete_months"]
    if not months:
        return {}, summary, None
    if months[-1] >= "9999-01":
        raise SeriesError(422, "InvalidForecast", "12 aylık tahmin takvim sınırını aşıyor.")
    points = monthly_history(
        db,
        dataset_id,
        scope,
        "revenue",
        entity,
        False,
        month_date(months[0] + "-01"),
        month_date(future_months(months[-1], 1)[0] + "-01"),
    )["points"]
    # A covered absence counts as zero only after the first observed sale.
    series = {}
    for point in points:
        if point["coverage"] == "complete":
            units = int(Decimal(point["actual"]) * 10000)
            if units or series:
                series[point["month"].isoformat()[:7]] = units
    quantities = None
    if scope == "product":
        quantities = {
            p["month"].isoformat()[:7]: int(p["actual"])
            for p in monthly_history(
                db,
                dataset_id,
                scope,
                "quantity",
                entity,
                False,
                month_date(months[0] + "-01"),
                month_date(future_months(months[-1], 1)[0] + "-01"),
            )["points"]
            if p["coverage"] == "complete"
        }
    return series, summary, quantities


def verified(row):
    from app.forecast_jobs import ArtifactError, load_artifact

    try:
        load_artifact(
            Path(os.getenv("MODEL_ARTIFACT_DIR", "artifacts/models")),
            row["artifact_path"],
            row["artifact_sha256"],
            row["algorithm"],
            row["fit_end"],
            automl=True,
        )
        return True
    except ArtifactError:
        return False


def history(db, dataset_id, scope, entity):
    with db.cursor(row_factory=dict_row) as cursor:
        rows = cursor.execute(
            """
            SELECT id, training_run_id, created_at, algorithm, active, experimental,
                fit_end, artifact_path, artifact_sha256
            FROM model_version WHERE dataset_id=%s AND scope=%s AND target='revenue'
            AND entity_id IS NOT DISTINCT FROM %s AND automl IS NOT NULL
            ORDER BY created_at DESC
            """,
            (dataset_id, scope, entity),
        ).fetchall()
    for row in rows:
        row["integrity"] = verified(row)
        del row["artifact_path"]
    return rows


def preview(db, dataset_id, scope, entity, mode):
    series, summary, quantities = inputs(db, dataset_id, scope, entity)
    info = automl.inspect_series(series, scope, mode, quantities)
    info["profile"]["dataset"] = summary
    return {**info, "models": history(db, dataset_id, scope, entity)}


def lock_series(db, dataset, scope, entity):
    db.execute(
        "SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (f"{dataset}:{scope}:{entity}",)
    )


def incumbent(db, key):
    with db.cursor(row_factory=dict_row) as cursor:
        return cursor.execute(
            """SELECT id, algorithm, experimental, artifact_path, artifact_sha256, fit_end
               FROM model_version WHERE dataset_id=%s AND scope=%s
               AND entity_id IS NOT DISTINCT FROM %s AND target='revenue' AND active""",
            key,
        ).fetchone()


# BÖLÜM | MODEL EĞİTİMİ
# Otomatik veya elle seçilen model için eğitim işini sıraya alır.
def enqueue(db, body):
    dataset, scope, entity = body.dataset_id, body.scope, body.entity_id
    series, _, quantities = inputs(db, dataset, scope, entity)
    info = automl.inspect_series(series, scope, body.mode, quantities)
    if info["profile"]["months"] < 12:
        raise SeriesError(422, "InsufficientHistory", "En az 12 ardışık tam ay gerekli.")
    candidates = {item["id"] for item in info["registry"] if item["enabled"]}
    if body.mode == "manual":
        if body.algorithm not in candidates:
            raise SeriesError(422, "InvalidAlgorithm", "Bu algoritma seri için uygun değil.")
        candidates = {body.algorithm, automl.BASE}
        if body.params and body.algorithm != "ses":
            raise SeriesError(422, "InvalidParameters", "Alfa yalnızca SES için geçerli.")
    elif body.algorithm or body.params:
        raise SeriesError(422, "InvalidAlgorithm", "Algoritma seçimi manuel moda özgüdür.")
    params = body.params.model_dump() if body.params else {}
    split = dict(
        version=VERSION,
        mode=body.mode,
        algorithm=body.algorithm,
        params=params,
        horizon=12,
        seed=42,
        implementation_sha256=IMPLEMENTATION,
        validation="expanding",
        test=None,
    )
    lock_series(db, dataset, scope, entity)
    key = dataset, scope, entity
    active = incumbent(db, key)
    with db.cursor(row_factory=dict_row) as cursor:
        previous = cursor.execute(
            """
            SELECT t.id, t.status, m.artifact_path, m.artifact_sha256, m.algorithm, m.fit_end,
                   m.active, t.split->>'incumbent' AS incumbent
            FROM training_run t LEFT JOIN model_version m ON t.id=m.training_run_id
            WHERE t.dataset_id=%s AND t.scope=%s AND t.entity_id IS NOT DISTINCT FROM %s
              AND t.target='revenue' AND (t.split - 'incumbent' - 'reference')=%s
              AND t.status <> 'Failed'
            ORDER BY t.created_at DESC LIMIT 1
            """,
            (dataset, scope, entity, Jsonb(split)),
        ).fetchone()
    if previous:
        matching = (
            body.mode == "manual"
            or previous["active"]
            or previous["incumbent"] == (str(active["id"]) if active else None)
        )
        if previous["status"] != "Completed" or (
            matching and not body.force and verified(previous)
        ):
            return {"id": previous["id"], "status": previous["status"], "cached": True}
    if active and body.mode != "manual":
        split["incumbent"] = str(active["id"])
        # Selecting an experimental preview must not lower the comparison standard.
        reference = active["algorithm"]
        if active["experimental"]:
            prior = db.execute(
                """SELECT algorithm FROM model_version WHERE dataset_id=%s AND scope=%s
                   AND entity_id IS NOT DISTINCT FROM %s AND target='revenue'
                   AND automl IS NOT NULL AND NOT experimental ORDER BY created_at DESC LIMIT 1""",
                key,
            ).fetchone()
            reference = prior[0] if prior else None
        if reference:
            split["reference"] = reference
            candidates.add(reference)
    run_id = db.execute(
        """
        INSERT INTO training_run(dataset_id,scope,entity_id,target,
                                 experiment_version,split,progress)
        VALUES(%s,%s,%s,'revenue',%s,%s,%s) RETURNING id
        """,
        (
            dataset,
            scope,
            entity,
            VERSION,
            Jsonb(split),
            Jsonb({"completed": 0, "total": len(candidates)}),
        ),
    ).fetchone()[0]
    return {"id": run_id, "status": "Pending"}


# Seriyi kilitle. Devam eden işin daha yeni bir kullanıcı seçimini ezmesini engelle.
# BÖLÜM | MODEL ETKİNLEŞTİRME
# Hangi modelin kullanılacağını veritabanında günceller.
def activate(db, model_id, *, automatic=False, expected=None):
    with db.cursor(row_factory=dict_row) as cursor:
        row = cursor.execute(
            """
            SELECT dataset_id,scope,entity_id,experimental,algorithm,
                   artifact_path,artifact_sha256,fit_end
            FROM model_version WHERE id=%s AND automl IS NOT NULL
            """,
            (model_id,),
        ).fetchone()
    if not row:
        raise SeriesError(404, "NotFound", "AutoML modeli bulunamadı.")
    if not automatic and not verified(row):
        raise SeriesError(
            409, "ArtifactIntegrityFailure", "Model dosyası eksik veya bozuk. Yeniden eğitin."
        )
    key = row["dataset_id"], row["scope"], row["entity_id"]
    lock_series(db, *key)
    active = incumbent(db, key)
    if active:
        # A newer activation (including an explicit rollback) wins over an in-flight job.
        if automatic and (
            str(active["id"]) != expected or (row["experimental"] and verified(active))
        ):
            return active["id"]
        db.execute("UPDATE model_version SET active=false WHERE id=%s", (active["id"],))
    db.execute("UPDATE model_version SET active=true WHERE id=%s", (model_id,))
    return model_id


# Eğitimin sonuçlarını kaydet. Manuel deneyi otomatik etkinleştirme.
# BÖLÜM | MODEL EĞİTİMİ
# Eğitim verisini hazırlar ve AutoML sonuçlarının kaydını yönetir.
def train_automl(connect, claim, root, dataset, scope, entity, split, digest):
    from app.forecast_jobs import _publish_artifact, enqueue_forecast, load_artifact

    if split.get("implementation_sha256") != IMPLEMENTATION:
        raise ValueError("AutoML implementation changed; enqueue a new run")
    started = perf_counter()
    with connect() as db:
        series, summary, quantities = inputs(db, dataset, scope, entity)
        checkpoints = db.execute(
            "SELECT checkpoints FROM training_run WHERE id=%s", (claim.run_id,)
        ).fetchone()[0]

    def checkpoint(name, result):
        with connect() as db:
            changed = db.execute(
                sql.SQL("""
                    UPDATE training_run SET checkpoints=checkpoints || %s,
                        stage=%s,
                        progress=jsonb_set(progress,'{{completed}}',
                            to_jsonb((SELECT count(*) FROM jsonb_object_keys(checkpoints || %s))))
                    WHERE {}
                """).format(OWNED),
                (Jsonb({name: result}), name, Jsonb({name: result}), *claim.owner),
            ).rowcount
            if not changed:
                raise RuntimeError("AutoML lease expired")

    model, report = automl.run(
        series,
        scope,
        mode=split["mode"],
        algorithm=split["algorithm"],
        params=split["params"],
        progress=checkpoint,
        checkpoints=checkpoints,
        reference=split.get("reference"),
        quantities=quantities,
    )
    report["profile"]["dataset"] = summary
    environment = {
        "python": platform.python_version(),
        "dependencies": {d.name: d.version for d in distributions()},
    }
    origins = report["origins"]
    report.update(
        validation_start=future_months(origins[0], 1)[0] if origins else None,
        validation_end=future_months(origins[-1], 12)[-1] if origins else None,
        policy=split,
        dataset_sha256=digest,
        environment=environment,
        training_seconds=perf_counter() - started,
    )
    path, checksum, predictions = _publish_artifact(root, claim, model, report)
    fit_end = month_date(model.fit_end + "-01")
    loaded = load_artifact(root, path, checksum, model.algorithm, fit_end, automl=True)
    values = loaded.forecast(12)
    if (
        len(values) != 12
        or values != model.forecast(12)
        or any(not 0 <= value < 10**20 for value in values)
    ):
        raise ValueError("Invalid saved forecast")
    total = len(report["results"])
    with connect() as db:
        changed = db.execute(
            sql.SQL("""UPDATE training_run SET status='Completed', stage='Published',
                       progress=%s, environment=%s WHERE {}""").format(OWNED),
            (Jsonb({"completed": total, "total": total}), Jsonb(environment), *claim.owner),
        ).rowcount
        if not changed:
            return False
        model_id = db.execute(
            """
            INSERT INTO model_version(training_run_id,dataset_id,scope,entity_id,target,
                algorithm,fit_start,fit_end,artifact_path,artifact_sha256,selection_reason,
                experimental,automl)
            VALUES (%s,%s,%s,%s,'revenue',%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id
            """,
            (
                claim.run_id,
                dataset,
                scope,
                entity,
                model.algorithm,
                model.fit_start + "-01",
                fit_end,
                path,
                checksum,
                report["reason"],
                not report["production"],
                Jsonb(report),
            ),
        ).fetchone()[0]
        for index, origin in enumerate(report["origins"]):
            db.execute(
                """INSERT INTO evaluation(model_id,partition,origin,horizon,metrics,
                                          predictions_path)
                   VALUES (%s,'validation',%s,12,%s,%s)""",
                (
                    model_id,
                    origin + "-01",
                    Jsonb(
                        {
                            k: v["folds"][index]["metrics"]
                            for k, v in report["results"].items()
                            if v["status"] == "success"
                        }
                    ),
                    predictions,
                ),
            )
        if split["mode"] != "manual":
            activate(db, model_id, automatic=True, expected=split.get("incumbent"))
        forecast = enqueue_forecast(
            db,
            dataset,
            model_id,
            future_months(model.fit_end, 1)[0] + "-01",
            12,
            scope,
            "revenue",
            entity,
        )
        db.execute(
            "UPDATE training_run SET forecast_id=%s WHERE id=%s", (forecast["id"], claim.run_id)
        )
    return True
