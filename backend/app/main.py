# FastAPI giriş noktası. React isteklerini oturum denetiminden geçirir, alan servislerine yollar
# ve HTTP hatalarını biçimlendirir.
import logging
import re
from contextvars import ContextVar
from datetime import date
from time import perf_counter
from typing import Annotated, Literal
from uuid import UUID, uuid4

import psycopg
from fastapi import BackgroundTasks, Depends, FastAPI, File, Form, Header, Request, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from psycopg.rows import dict_row
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException

from app import accounts, automl_store, synthetic
from app.astra_research import register_iowa_research
from app.automl_monitor import register_monitor
from app.config import Settings
from app.dataset_import import MAX_CSV_BYTES, get_attempt, import_csv
from app.day21_revenue import available_months, estimate, read_baseline
from app.experiment_contracts import load_contract
from app.forecast_jobs import (
    dataset_training_contract,
    enqueue_forecast,
    list_forecasts,
    read_model_evaluation,
    read_run,
)
from app.monthly_sales import (
    SeriesError,
    list_entities,
    month_date,
    monthly_eligibility,
    monthly_history,
    series_coverage,
)
from app.observability import configure_logging
from app.ready_datasets import available_datasets, data_root, find_or_import
from app.run_queue import Queue
from app.schemas import ForecastRequest, Mode, Scope, TrainingRequest
from app.training import submit_training

settings = Settings.from_environment()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)


# Sağlık ve kimlik uçları herkese açık. Kalan uçlarda oturumu sunucuda doğrula.
# BÖLÜM | OTURUM KONTROLÜ
# Hesap ve sağlık kontrolleri dışındaki isteklerde accounts.workspace ile oturumu doğrular.
# Geçerli oturum yoksa 401 döndürür.
workspace_id: ContextVar[str] = ContextVar("workspace_id")


async def require_session(request: Request):
    if request.url.path.startswith(("/api/v1/auth/", "/api/v1/health/")):
        return
    owner = await run_in_threadpool(accounts.workspace, request)
    if not owner:
        raise HTTPException(401, "Giriş yapmalısın.")
    workspace_id.set(owner)


app = FastAPI(
    dependencies=[Depends(require_session)], title="Sales Forecasting API", version="0.1.0"
)
app.include_router(accounts.router)
register_iowa_research(app)


# BÖLÜM | YAPAY VERİ
# Lab.tsx ayarlarını synthetic.preview işlevine iletir.
# Adet, ciro ve son 12 ayın hata ölçümlerini veritabanına yazmadan döndürür.
@app.post("/api/v1/synthetic")
def simulate(scenario: synthetic.Scenario):
    return synthetic.preview(scenario)


REQUEST_ID_PATTERN = re.compile(r"[A-Za-z0-9._-]{1,64}")


def error_response(request: Request, status: int, code: str, message: str, details=None):
    return JSONResponse(
        status_code=status,
        content={
            "error": {"code": code, "message": message, "details": details or {}},
            "request_id": request.state.request_id,
        },
    )


def series_error_response(request: Request, error: SeriesError):
    """Alan hatasını, istemcinin beklediği hata kodu ve istek kimliği ile sun."""
    return error_response(request, error.status, error.code, str(error))


@app.middleware("http")
async def request_context(request: Request, call_next):
    supplied = request.headers.get("X-Request-ID", "")
    request.state.request_id = supplied if REQUEST_ID_PATTERN.fullmatch(supplied) else uuid4().hex
    started = perf_counter()
    try:
        response = await call_next(request)
    except Exception as error:
        logger.error(
            "request_failed",
            extra={
                "context": {
                    "request_id": request.state.request_id,
                    "exception": type(error).__name__,
                }
            },
        )
        response = error_response(request, 500, "InternalError", "Unexpected server error")
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Request-ID"] = request.state.request_id
    route = request.scope.get("route")
    logger.info(
        "request_completed",
        extra={
            "context": {
                "request_id": request.state.request_id,
                "method": request.method,
                "route": getattr(route, "path", None),
                "status": response.status_code,
                "duration_ms": round((perf_counter() - started) * 1000, 2),
            }
        },
    )
    return response


@app.exception_handler(HTTPException)
async def http_error(request: Request, error: HTTPException):
    code = {404: "NotFound", 503: "StorageFailure"}.get(error.status_code, "HttpError")
    response = error_response(request, error.status_code, code, error.detail)
    if error.headers:
        response.headers.update(error.headers)
    return response


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, error: RequestValidationError):
    fields = [
        {"field": ".".join(map(str, item["loc"])), "reason": item["type"]}
        for item in error.errors()
    ]
    return error_response(request, 422, "ValidationFailure", "Invalid request", {"fields": fields})


@app.get("/api/v1/health/live")
def liveness():
    return {"status": "alive"}


# BÖLÜM | VERİTABANI BAĞLANTISI
# Uygulama ayarlarıyla PostgreSQL bağlantısı açar.
# Satışlar ve tahmin işleri burada tutulur, hesap oturumları için accounts.py SQLite kullanır.
def connect_database():
    return psycopg.connect(
        host=settings.db_host,
        port=settings.db_port,
        dbname=settings.db_name,
        user=settings.db_user,
        password=settings.db_password,
        connect_timeout=2,
    )


def open_database():
    # Each request and its profiling task use fresh, restricted connections.
    owner = workspace_id.get()
    connection = connect_database()
    try:
        connection.execute("SET ROLE sales_workspace_api")
        connection.execute("SELECT set_config('sales.owner', %s, false)", (owner,))
        connection.commit()
        return connection
    except Exception:
        connection.close()
        raise


@app.get("/api/v1/health/ready")
def readiness():
    try:
        with connect_database() as connection:
            connection.execute("SELECT 1")
    except psycopg.Error as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error
    return {"status": "ready"}


IMPORT_ERRORS = {
    "ValidationFailure": (422, "CSV import validation failed"),
    "DuplicateImport": (409, "This CSV has already been imported"),
    "IdempotencyConflict": (409, "Idempotency key was already used for a different upload"),
    "StorageFailure": (503, "CSV import could not be committed"),
}


# Veri kaydı tamamlandıktan sonra profil çıkar. Geçici hata içe aktarmayı geri almamalı.
def analyze_import(dataset_id):
    # Import committed first. A transient profiling failure is retried on first preview.
    try:
        with open_database() as connection:
            automl_store.dataset_summary(connection, dataset_id)
    except (SeriesError, psycopg.Error):
        logger.warning("dataset_profile_unavailable")


# BÖLÜM | CSV YÜKLEME
# CSV ve veri açıklamasını dataset_import.py içindeki import_csv ile işler.
# Başarılı yüklemede veri analizini arka planda başlatır.
@app.post(
    "/api/v1/datasets/import",
    status_code=201,
    responses={409: {"description": "Duplicate CSV"}, 503: {"description": "Storage failure"}},
)
# Sınırın bir bayt fazlasını okuyarak fazla büyük yüklemeyi ayırt et.
def upload_dataset(
    request: Request,
    background: BackgroundTasks,
    file: Annotated[UploadFile | None, File()] = None,
    metadata: Annotated[str | None, Form()] = None,
    idempotency_key: Annotated[str | None, Header(pattern=r"^[A-Za-z0-9._:-]{1,128}$")] = None,
):
    raw = file.file.read(MAX_CSV_BYTES + 1) if file is not None else None
    try:
        summary = import_csv(open_database, raw, metadata, idempotency_key)
    except psycopg.Error as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error
    if summary["error_code"] is None:
        background.add_task(analyze_import, summary["dataset_id"])
    return import_response(request, summary)


def import_response(request: Request, summary):
    payload = jsonable_encoder(summary)
    code = summary["error_code"]
    if code is None:
        return payload
    status, message = IMPORT_ERRORS[code]
    return error_response(request, status, code, message, payload)


@app.get("/api/v1/datasets/ready")
def list_ready_datasets():
    return {"items": [item.id for item in available_datasets(data_root())]}


# BÖLÜM | HAZIR VERİ SETLERİ
# Seçilen örnek daha önce yüklendiyse kimliğini döndürür.
# Yeni örneği içe aktarır ve arayüze kullanacağı veri seti kimliğini verir.
@app.post("/api/v1/datasets/ready/{key}")
def select_ready_dataset(request: Request, key: str, background: BackgroundTasks):
    root = data_root()
    item = next((item for item in available_datasets(root) if item.id == key), None)
    if item is None:
        raise HTTPException(status_code=404, detail="Hazır veri seti bulunamadı.")
    metadata = item.metadata(root)
    try:
        saved_id, summary = find_or_import(open_database, root, item, metadata)
        if saved_id is not None:
            return {"dataset_id": saved_id}
    except psycopg.Error as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error
    if summary["error_code"] in (None, "DuplicateImport"):
        background.add_task(analyze_import, summary["dataset_id"])
        return {"dataset_id": summary["dataset_id"]}
    return import_response(request, summary)


@app.get("/api/v1/imports/{attempt_id}")
def read_import_attempt(attempt_id: UUID):
    try:
        summary = get_attempt(open_database, attempt_id)
    except psycopg.Error as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error
    if summary is None:
        raise HTTPException(status_code=404, detail="Import attempt not found")
    return summary


# BÖLÜM | AY İÇİ CİRO TAHMİNİ
# Ay başı tahmin dosyasını seçilen ay için okur. estimate, ay içindeki satışları ve seçilen
# yöntemi kullanarak ay sonu cirosunu günceller.
@app.post("/api/v1/datasets/{dataset_id}/day21-revenue")
def day21_revenue(
    request: Request,
    dataset_id: UUID,
    month: Annotated[str, Form(pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$")],
    baseline: Annotated[UploadFile, File()],
    complete_through: Annotated[date | None, Form()] = None,
    method: Annotated[
        Literal["day21_calendar_v1", "day21_tempo_v1", "early_tempo_v1", "daily_tempo_v1"], Form()
    ] = "day21_calendar_v1",
):
    try:
        start = month_date(month + "-01")
        if not 2 <= start.year <= 9998:
            raise ValueError("Tahmin ayı desteklenen tarih aralığında olmalı.")
        raw = baseline.file.read(5 * 1024 * 1024 + 1)
        if len(raw) > 5 * 1024 * 1024:
            raise ValueError("Ay başı tahmin dosyası en fazla 5 MB olabilir.")
        forecasts = read_baseline(raw, month)
        with open_database() as connection:
            return estimate(connection, dataset_id, start, complete_through, forecasts, method)
    except SeriesError as error:
        return series_error_response(request, error)
    except ValueError as error:
        return error_response(request, 422, "InvalidBaseline", str(error))
    except psycopg.Error as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error


# BÖLÜM | SATIŞ GEÇMİŞİ
# Veri seti, tarih aralığı ve kapsamı monthly_history işlevine iletir.
# Arayüz her ayın satış değerini ve verinin tamlık durumunu alır.
@app.get("/api/v1/datasets/{dataset_id}/sales")
def dataset_sales(
    request: Request,
    dataset_id: UUID,
    start: str,
    end: str,
    scope: str = "company",
    target: str = "revenue",
    entity_id: str | None = None,
    unknown: bool = False,
):
    try:
        start_month, end_month = month_date(start), month_date(end)
        with open_database() as connection:
            return monthly_history(
                connection, dataset_id, scope, target, entity_id, unknown, start_month, end_month
            )
    except SeriesError as error:
        return series_error_response(request, error)
    except psycopg.Error as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error


@app.get("/api/v1/datasets/{dataset_id}/eligibility")
def dataset_eligibility(
    request: Request,
    dataset_id: UUID,
    cutoff: str,
    scope: str = "company",
    target: str = "revenue",
    entity_id: str | None = None,
):
    try:
        cutoff_month = month_date(cutoff)
        with open_database() as connection:
            return monthly_eligibility(
                connection, dataset_id, scope, target, entity_id, cutoff_month
            )
    except SeriesError as error:
        return series_error_response(request, error)
    except psycopg.Error as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error


@app.get("/api/v1/datasets/{dataset_id}/series-coverage")
def dataset_series_coverage(request: Request, dataset_id: UUID, scope: str, cutoff: str):
    try:
        with open_database() as connection:
            return series_coverage(connection, dataset_id, scope, month_date(cutoff))
    except SeriesError as error:
        return series_error_response(request, error)
    except psycopg.Error as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error


register_monitor(app, lambda: open_database())


# BÖLÜM | MODEL SEÇİMİ
# automl_store.preview, seçilen satış geçmişini inceler.
# Eğitim başlamadan uygun yöntemleri ve önceki model sürümlerini arayüze bildirir.
@app.get("/api/v1/automl")
def automl_preview(
    request: Request,
    dataset_id: UUID,
    scope: Scope,
    entity_id: str | None = None,
    mode: Mode = "auto",
):
    try:
        with open_database() as connection:
            return automl_store.preview(connection, dataset_id, scope, entity_id, mode)
    except SeriesError as error:
        return series_error_response(request, error)
    except psycopg.Error as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error


# BÖLÜM | MODEL ETKİNLEŞTİRME
# automl_store.activate önce model dosyasını doğrular.
# Seçilen seri için eski sürümü pasifleştirip yeni sürümü etkinleştirir ve kimliğini döndürür.
@app.post("/api/v1/models/{model_id}/activate")
def activate_model(request: Request, model_id: UUID):
    try:
        with open_database() as connection:
            return {"id": automl_store.activate(connection, model_id)}
    except SeriesError as error:
        return series_error_response(request, error)
    except psycopg.Error as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error


@app.get("/api/v1/experiments/{version}")
def experiment_contract(request: Request, version: str, dataset_id: UUID | None = None):
    try:
        if dataset_id is not None:
            with open_database() as connection:
                _, experiment = dataset_training_contract(connection, dataset_id, version)
                return experiment
        return load_contract(version)
    except SeriesError as error:
        return series_error_response(request, error)
    except psycopg.Error as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


# BÖLÜM | MODEL EĞİTİMİ
# training.py içindeki submit_training, Training.tsx’ten gelen eğitim talebini sıraya alır.
# HTTP 202 talebin kabul edildiğini bildirir. Arayüz, dönen iş kimliğiyle eğitimi takip eder.
@app.post("/api/v1/training-runs", status_code=202)
def create_training_run(request: Request, body: TrainingRequest):
    try:
        with open_database() as connection:
            result = submit_training(connection, body)
        return result
    except SeriesError as error:
        return series_error_response(request, error)
    except psycopg.Error as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error


# BÖLÜM | SATIŞ TAHMİNİ
# Forecast.tsx seçimlerini enqueue_forecast ile doğrulayıp sıraya alır.
# 202 yanıtındaki iş kimliğiyle arayüz daha sonra sonucu sorgular.
@app.post("/api/v1/forecast-runs", status_code=202)
def create_forecast_run(request: Request, body: ForecastRequest):
    try:
        with open_database() as connection:
            result = enqueue_forecast(
                connection,
                body.dataset_id,
                body.model_id,
                body.fiscal_start,
                settings.max_forecast_horizon,
                body.scope,
                body.target,
                body.entity_id,
            )
        return result
    except SeriesError as error:
        return series_error_response(request, error)
    except psycopg.Error as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error


def run_details(queue: Queue, run_id: UUID):
    try:
        with open_database() as connection:
            result = read_run(connection, queue, run_id)
    except psycopg.Error as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error
    if result is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return result


# BÖLÜM | EĞİTİM DURUMU
# Training.tsx, run_id ile eğitim kaydını sorgular. run_details mevcut durumu döndürür, bu
# kimlikte bir iş yoksa 404 verir.
@app.get("/api/v1/training-runs/{run_id}")
def training_details(run_id: UUID):
    return run_details(Queue.TRAINING, run_id)


# BÖLÜM | MODEL BAŞARISI
# Model kimliğiyle kayıtlı değerlendirmeyi okur.
# Evaluation.tsx, bu sonuçlarla yöntemlerin geçmiş satışları ne kadar iyi tahmin ettiğini gösterir.
@app.get("/api/v1/models/{model_id}/evaluation")
def model_evaluation(model_id: UUID):
    try:
        with open_database() as connection:
            result = read_model_evaluation(connection, model_id)
    except psycopg.Error as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error
    if result is None:
        raise HTTPException(status_code=404, detail="Model not found")
    return result


# BÖLÜM | TAHMİN SONUCU
# Forecast.tsx iş kimliğiyle durumu sorar. read_run, tamamlanmış işlerde yanıta aylık tahmin
# değerlerini de ekler.
@app.get("/api/v1/forecast-runs/{run_id}")
def forecast_details(run_id: UUID):
    return run_details(Queue.FORECAST, run_id)


@app.get("/api/v1/datasets/{dataset_id}")
def dataset_details(dataset_id: UUID):
    try:
        with open_database() as connection, connection.cursor(row_factory=dict_row) as cursor:
            row = cursor.execute(
                """
                SELECT d.id, d.policy_version, d.currency, d.coverage, d.source, d.created_at,
                       stats.sale_count, stats.first_sale, stats.last_sale
                FROM dataset d
                CROSS JOIN LATERAL (
                    SELECT count(*) AS sale_count, min(sale_date) AS first_sale,
                           max(sale_date) AS last_sale
                    FROM sale WHERE dataset_id = d.id
                ) stats WHERE d.id = %s
                """,
                (dataset_id,),
            ).fetchone()
    except psycopg.Error as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error
    if row is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    row["day15_months"] = available_months(row["coverage"], 15)
    row["day17_months"] = available_months(row["coverage"], 17)
    row["day21_months"] = available_months(row["coverage"])
    return row


@app.get("/api/v1/datasets/{dataset_id}/entities")
def dataset_entities(
    request: Request,
    dataset_id: UUID,
    scope: str,
    query: str = "",
    offset: int = 0,
    limit: int = 50,
):
    try:
        with open_database() as connection:
            return list_entities(connection, dataset_id, scope, query, offset, limit)
    except SeriesError as error:
        return series_error_response(request, error)
    except psycopg.Error as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error


# BÖLÜM | KAYITLI TAHMİNLER
# Tamamlanan tahminleri veri seti, kapsam ve hedefe göre filtreler. offset başlangıç sırasını,
# limit tek seferde dönecek kayıt sayısını belirler.
@app.get("/api/v1/forecast-runs")
def completed_forecasts(
    request: Request,
    dataset_id: UUID | None = None,
    scope: Scope | None = None,
    target: Literal["revenue", "quantity"] | None = None,
    offset: int = 0,
    limit: int = 50,
):
    try:
        with open_database() as connection:
            return list_forecasts(connection, dataset_id, scope, target, offset, limit)
    except SeriesError as error:
        return series_error_response(request, error)
    except psycopg.Error as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error
