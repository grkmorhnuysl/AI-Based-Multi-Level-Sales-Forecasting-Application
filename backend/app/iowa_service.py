"""Persist optional Iowa training, fixed-origin forecasts and scenarios."""

from time import perf_counter
from uuid import uuid4

from psycopg import Error
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.iowa_import import IowaInput
from app.iowa_models import VERSION, forecast_points, shift, stable_hash, train

PROFILE = {
    "id": "iowa-class-e",
    "currency": "USD",
    "geography": "county_fips",
    "customer": "licensed_retail_store",
    "industry": "class_e_liquor_wholesale",
    "source": "https://data.iowa.gov/catalog/dataset/1051",
    "target": "positive_gross_sales_dollars_by_order_month",
    "scopes": ["company", "region", "product", "customer"],
}
COMPANY = "iowa_wholesaler"
SCENARIOS = {
    "normal": (0, 0, (), tuple(range(1, 13))),
    "favorable_economy": (0.03, -0.01, (), tuple(range(1, 13))),
    "economic_crisis": (-0.08, 0.01, (), tuple(range(1, 13))),
    "geopolitical_disruption": (-0.05, 0.05, (), tuple(range(1, 7))),
    "regional_disaster": (-0.15, 0, ("19113", "19103", "19031"), (7, 8, 9)),
    "custom": (0, 0, (), tuple(range(1, 13))),
}


def require_row(row, kind):
    if row is None:
        raise IowaInput("IowaNotFound", f"Iowa {kind} not found", status=404)
    return row


def datasets(connection):
    with connection.cursor(row_factory=dict_row) as cursor:
        return cursor.execute(
            """SELECT id, profile_id, name, source_version, sha256, source_bytes,
                      first_month, last_month, statistics, created_at FROM iowa_dataset
               ORDER BY created_at DESC LIMIT 100"""
        ).fetchall()


def sales_history(connection, dataset_id, scope, entity, start, end):
    row = connection.execute(
        "SELECT first_month, last_month FROM iowa_dataset WHERE id = %s", (dataset_id,)
    ).fetchone()
    first, last = require_row(row, "dataset")
    start = start or max(first, shift(last, -119))
    end = end or last
    if end < start or end > shift(start, 119):
        raise IowaInput("IowaHistoryRange", "History must cover between one and 120 months")
    rows = connection.execute(
        """SELECT month, cents, bottles FROM iowa_month
           WHERE dataset_id = %s AND scope = %s AND entity = %s AND month BETWEEN %s AND %s
           ORDER BY month""",
        (dataset_id, scope, entity, start, end),
    ).fetchall()
    return [
        {"month": month, "revenue": cents / 100, "bottles": bottles}
        for month, cents, bottles in rows
    ]


def entities(connection, dataset_id, scope, query, offset):
    found = connection.execute(
        """SELECT DISTINCT entity FROM iowa_month
           WHERE dataset_id = %s AND scope = %s AND strpos(lower(entity), lower(%s)) > 0
           ORDER BY entity LIMIT 101 OFFSET %s""",
        (dataset_id, scope, query, offset),
    ).fetchall()
    return {"items": [row[0] for row in found[:100]], "has_more": len(found) > 100}


def save_snapshot(connection, snapshot, expected):
    checksum = stable_hash(snapshot)
    if expected and checksum != expected:
        raise IowaInput("IowaExternalHash", "External snapshot SHA-256 differs from expected value")
    connection.execute(
        """INSERT INTO iowa_external_snapshot VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
           ON CONFLICT (sha256) DO NOTHING""",
        (
            checksum,
            snapshot["series"],
            snapshot["source"],
            snapshot["version"],
            snapshot["geography"],
            snapshot["published_at"],
            snapshot["revised_at"],
            Jsonb(snapshot["observations"]),
        ),
    )
    return checksum


def enqueue(connection, dataset_id, scope, origin, method):
    require_row(
        connection.execute("SELECT id FROM iowa_dataset WHERE id = %s", (dataset_id,)).fetchone(),
        "dataset",
    )
    candidate = uuid4()
    existing = connection.execute(
        """INSERT INTO iowa_model
           (id, dataset_id, scope, origin, requested_method, status, version)
           VALUES (%s,%s,%s,%s,%s,'Pending',%s) ON CONFLICT DO NOTHING RETURNING id""",
        (candidate, dataset_id, scope, origin, method, VERSION),
    ).fetchone()
    if not existing:
        existing = connection.execute(
            """SELECT id FROM iowa_model WHERE dataset_id=%s AND scope=%s AND origin=%s
               AND requested_method=%s AND version=%s""",
            (dataset_id, scope, origin, method, VERSION),
        ).fetchone()
    return model_record(connection, existing[0])


def model_record(connection, model_id):
    with connection.cursor(row_factory=dict_row) as cursor:
        row = require_row(
            cursor.execute(
                """SELECT m.id, m.dataset_id, m.scope, m.origin, m.requested_method, m.status,
                      m.error_code, m.version, m.artifact_sha256,
                      m.artifact - 'predictions' - 'bands' AS provenance,
                      d.sha256 AS dataset_sha256
               FROM iowa_model m JOIN iowa_dataset d ON d.id=m.dataset_id WHERE m.id=%s""",
                (model_id,),
            ).fetchone(),
            "model",
        )
    return row


def process_once(connect):
    with connect() as connection:
        candidates = connection.execute(
            """SELECT id FROM iowa_model WHERE status IN ('Pending','Processing')
               ORDER BY created_at, id LIMIT 32"""
        ).fetchall()
        for (candidate,) in candidates:
            lock = f"iowa-training:{candidate}"
            acquired = connection.execute(
                "SELECT pg_try_advisory_lock(hashtextextended(%s,0))", (lock,)
            ).fetchone()[0]
            if not acquired:
                continue
            try:
                job = connection.execute(
                    """UPDATE iowa_model SET status='Processing'
                       WHERE id=%s AND status IN ('Pending','Processing')
                       RETURNING dataset_id, scope, origin, requested_method""",
                    (candidate,),
                ).fetchone()
                connection.commit()
                if job is None:
                    continue
                started = perf_counter()
                try:
                    artifact = train(connection, *job)
                    artifact["training_seconds"] = round(perf_counter() - started, 3)
                    connection.execute(
                        """UPDATE iowa_model SET status='Completed', artifact=%s, artifact_sha256=%s
                           WHERE id=%s""",
                        (Jsonb(artifact), stable_hash(artifact), candidate),
                    )
                    connection.commit()
                except IowaInput as failure:
                    fail_model(connection, candidate, failure.code)
                except (Error, ValueError, ArithmeticError, OSError, RuntimeError):
                    fail_model(connection, candidate, "IowaTrainingFailure")
                return True
            finally:
                connection.execute("SELECT pg_advisory_unlock(hashtextextended(%s,0))", (lock,))
    return False


def fail_model(connection, candidate, code):
    connection.rollback()
    connection.execute(
        "UPDATE iowa_model SET status='Failed', error_code=%s WHERE id=%s", (code, candidate)
    )
    connection.commit()


def publish_forecast(connection, model_id, entity, horizon):
    row = require_row(
        connection.execute(
            "SELECT status, scope, artifact, artifact_sha256 FROM iowa_model WHERE id=%s",
            (model_id,),
        ).fetchone(),
        "model",
    )
    status, scope, artifact, digest = row
    if status != "Completed":
        raise IowaInput("IowaModelNotReady", "Training has not completed", status=409)
    if stable_hash(artifact) != digest:
        raise IowaInput(
            "IowaArtifactIntegrity", "Stored model artifact failed verification", status=409
        )
    entity = COMPANY if entity is None and scope == "company" else entity
    if entity is None:
        raise IowaInput("IowaEntityRequired", "A series identifier is required")
    if scope == "company" and entity != COMPANY:
        raise IowaInput("IowaInvalidCompany", "Company scope uses the Iowa wholesaler identifier")
    points = forecast_points(artifact, entity, horizon)
    key = connection.execute(
        """INSERT INTO iowa_forecast (id,model_id,entity,horizon,points) VALUES (%s,%s,%s,%s,%s)
           ON CONFLICT DO NOTHING RETURNING id""",
        (uuid4(), model_id, entity, horizon, Jsonb(points)),
    ).fetchone()
    if key is None:
        key = connection.execute(
            "SELECT id FROM iowa_forecast WHERE model_id=%s AND entity=%s AND horizon=%s",
            (model_id, entity, horizon),
        ).fetchone()
    return forecast_record(connection, key[0])


def forecast_record(connection, forecast_id):
    with connection.cursor(row_factory=dict_row) as cursor:
        row = require_row(
            cursor.execute(
                """SELECT f.id,f.model_id,f.entity,f.horizon,f.points,f.created_at,
                      m.dataset_id,m.scope,m.origin,m.version,
                      d.sha256 AS dataset_sha256,m.artifact_sha256
               FROM iowa_forecast f JOIN iowa_model m ON m.id=f.model_id
               JOIN iowa_dataset d ON d.id=m.dataset_id WHERE f.id=%s""",
                (forecast_id,),
            ).fetchone(),
            "forecast",
        )
    return row | {"currency": "USD", "mode": "fixed_origin"}


def forecast_index(connection, dataset_id):
    with connection.cursor(row_factory=dict_row) as cursor:
        return cursor.execute(
            """SELECT f.id,f.model_id,f.entity,f.horizon,m.scope,m.origin
               FROM iowa_forecast f JOIN iowa_model m ON m.id=f.model_id WHERE m.dataset_id=%s
               ORDER BY f.created_at DESC LIMIT 100""",
            (dataset_id,),
        ).fetchall()


def area_share(connection, forecast, counties):
    if not counties:
        return 1.0
    if forecast["scope"] == "region":
        return float(forecast["entity"] in counties)
    product = forecast["entity"] if forecast["scope"] == "product" else None
    customer = forecast["entity"] if forecast["scope"] == "customer" else None
    total, local = connection.execute(
        """SELECT sum(cents), sum(cents) FILTER (WHERE county_fips = ANY(%s))
           FROM iowa_sale WHERE dataset_id=%s AND ordered_on >= %s AND ordered_on < %s
             AND (%s::text IS NULL OR sku=%s) AND (%s::text IS NULL OR store_id=%s)""",
        (
            list(counties),
            forecast["dataset_id"],
            shift(forecast["origin"], -12),
            forecast["origin"],
            product,
            product,
            customer,
            customer,
        ),
    ).fetchone()
    return float((local or 0) / total) if total else 0.0


def create_scenario(connection, forecast_id, requested):
    forecast = forecast_record(connection, forecast_id)
    quantity, price, counties, steps = SCENARIOS[requested["kind"]]
    quantity = (
        requested["quantity_change"] if requested["quantity_change"] is not None else quantity
    )
    price = requested["price_change"] if requested["price_change"] is not None else price
    counties = requested["county_fips"] if requested["county_fips"] is not None else counties
    steps = requested["steps"] if requested["steps"] is not None else steps
    share = area_share(connection, forecast, counties)
    multiplier = (1 + quantity) * (1 + price)
    points = [
        {
            "month": row["month"],
            "revenue": round(
                row["revenue"] * (1 + share * (multiplier - 1) if n in steps else 1), 2
            ),
        }
        for n, row in enumerate(forecast["points"], start=1)
    ]
    assumptions = {
        "kind": requested["kind"],
        "quantity_change": quantity,
        "price_change": price,
        "county_fips": counties,
        "steps": steps,
        "regional_share": share,
        "classification": "conditional_assumptions",
    }
    key = uuid4()
    connection.execute(
        "INSERT INTO iowa_scenario (id,forecast_id,assumptions,points) VALUES (%s,%s,%s,%s)",
        (key, forecast_id, Jsonb(assumptions), Jsonb(points)),
    )
    return {
        "id": key,
        "forecast_id": forecast_id,
        "assumptions": assumptions,
        "points": points,
        "currency": "USD",
    }


def scenario_index(connection, forecast_id):
    with connection.cursor(row_factory=dict_row) as cursor:
        return cursor.execute(
            """SELECT id,forecast_id,assumptions,points,created_at FROM iowa_scenario
               WHERE forecast_id=%s ORDER BY created_at DESC LIMIT 100""",
            (forecast_id,),
        ).fetchall()
