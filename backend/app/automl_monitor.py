# Model sonrası izleme. API üzerinden gerçekleşen ayları kayıtlı tahminle karşılaştırır.
"""Describe accepted rows and score an immutable forecast on a later snapshot."""

from uuid import UUID

from fastapi import HTTPException

from app.automl_store import dataset_summary
from app.forecast_monitoring import SavedPoint, monitor
from app.model_series import indexed_month, month_index
from app.monthly_sales import SeriesError, month_date, monthly_history


def quality(db, dataset_id):
    try:
        summary = dataset_summary(db, dataset_id)
    except SeriesError as exc:
        raise HTTPException(exc.status, str(exc)) from exc
    return {
        **summary,
        "monitoring": recent_reviews(db, dataset_id, summary["complete_months"]),
        "price_changes": summary["products_with_price_changes"],
        "missing_country": round(100 * (summary["missing_country_rate"] or 0), 2),
        "missing_customer": round(100 * (summary["missing_customer_rate"] or 0), 2),
    }


def review(db, run_id, dataset_id):
    row = db.execute(
        """
        SELECT f.scope, f.entity_id, f.fit_end, d.id, m.fit_start, n.coverage,
               n.canonical_sha256, d.source ->> 'series_source_id', n.source ->> 'series_source_id'
        FROM forecast_run f JOIN dataset d ON d.id = f.dataset_id
        JOIN model_version m ON m.id = f.model_id JOIN dataset n ON n.id = %s
        WHERE f.id = %s AND f.status = 'Completed' AND f.target = 'revenue'
          AND n.policy_version = d.policy_version AND d.currency = n.currency
    """,
        (dataset_id, run_id),
    ).fetchone()
    if not row:
        raise HTTPException(404, "Tamamlanmış tahmin veya uyumlu veri bulunamadı.")
    scope, entity, end, old, start, after, digest, a, b = row
    if (
        old == dataset_id
        or a != b
        or any(key in (b or "").lower().replace("_", "-") for key in ("iowa", "uk-mmo"))
    ):
        raise HTTPException(409, "Aynı kaynağın yeni bir sürümünü seçin.")
    origin = end.isoformat()[:7]
    complete = set(after["complete_months"])
    closed = max(complete, default="")
    if closed <= origin:
        raise HTTPException(409, "Tahmin sonrasında kapanmış yeni ay yok.")
    entity = entity or None

    def history(key, stop):
        try:
            data = monthly_history(db, key, scope, "revenue", entity, False, start, stop)
        except SeriesError as exc:
            raise HTTPException(409, "Seri yeni veride bulunamadı.") from exc
        return {
            p["month"].isoformat()[:7]: p["actual"]
            for p in data["points"]
            if p["coverage"] == "complete"
        }

    prior = history(old, month_date(indexed_month(month_index(origin) + 1) + "-01"))
    saved = db.execute(
        "SELECT target_month,value FROM forecast_point WHERE run_id=%s ORDER BY 1", (run_id,)
    ).fetchall()
    last = saved[-1][0].isoformat()[:7]
    actual = history(dataset_id, month_date(indexed_month(month_index(last) + 1) + "-01"))
    if not prior or any(actual.get(k) != value for k, value in prior.items()):
        raise HTTPException(409, "Geçmiş satışlar uyuşmuyor. Aynı serinin devamını seçin.")
    key = entity or "company"
    result = monitor(
        [SavedPoint(key, m.isoformat()[:7], float(v)) for m, v in saved],
        run_id=str(run_id),
        origin=origin,
        scope=scope,
        unit="GBP",
        actuals={k: {key: float(v)} for k, v in actual.items()},
        snapshot_sha256=digest,
        complete_months=complete,
        closed_through=closed,
        max_wape=30,
        max_absolute_bias=10,
        max_new_series_percent=100,
    )
    months = sum(m.isoformat()[:7] in actual for m, _ in saved)
    trigger = months >= 3 and any(r["kind"] in ("wape", "bias") for r in result["reviews"])
    reason = (
        "WAPE %30 veya mutlak sapma %10 sınırını aştı. Yeniden eğitimi inceleyin."
        if trigger
        else "Üç ölçülebilir ay bekleniyor."
        if months < 3
        else "Toplam satış sıfır, oranlar tanımsız."
        if result["metrics"]["wape_percent"] is None
        else "İzleme eşikleri aşılmadı."
    )
    return {**result, "months": months, "retrain": trigger, "reason": reason}


def recent_reviews(db, dataset_id, complete):
    """Only automatically link snapshots with an explicit common source identity."""
    if not complete:
        return []
    runs = db.execute(
        """
        SELECT f.id, f.scope, f.entity_id
        FROM dataset n JOIN dataset d
          ON n.source->>'series_source_id' = d.source->>'series_source_id'
        JOIN forecast_run f ON d.id=f.dataset_id
        JOIN model_version m ON m.id=f.model_id
        WHERE n.id=%s AND d.id<>n.id AND f.status='Completed' AND m.active
          AND f.fiscal_start<=%s AND f.target='revenue'
        ORDER BY f.completed_at DESC, f.id LIMIT 5
        """,
        (dataset_id, month_date(max(complete) + "-01")),
    ).fetchall()
    matches = []
    for run_id, scope, entity in runs:
        try:
            result = review(db, run_id, dataset_id)
        except HTTPException as exc:
            if exc.status_code not in (404, 409):
                raise
            continue
        if result["months"]:
            matches.append({**result, "scope": scope, "entity": entity})
    return matches


def register_monitor(app, connect):
    @app.get("/api/v1/datasets/{dataset_id}/quality")
    def dataset_quality(dataset_id: UUID):
        with connect() as db:
            return quality(db, dataset_id)

    @app.get("/api/v1/forecasts/{run_id}/monitor")
    def monitor_forecast(run_id: UUID, dataset_id: UUID):
        with connect() as db:
            return review(db, run_id, dataset_id)
