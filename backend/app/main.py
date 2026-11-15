import logging
import re
from time import perf_counter
from typing import Annotated
from uuid import UUID, uuid4

import psycopg
from fastapi import FastAPI, File, Form, Header, Request, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.config import Settings
from app.dataset_import import MAX_CSV_BYTES, get_attempt, import_csv
from app.monthly_sales import SeriesError, month_date, monthly_eligibility, monthly_history
from app.observability import configure_logging

settings = Settings.from_environment()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)
app = FastAPI(title="Sales Forecasting API", version="0.1.0")
REQUEST_ID_PATTERN = re.compile(r"[A-Za-z0-9._-]{1,64}")


def error_response(request: Request, status: int, code: str, message: str, details=None):
    return JSONResponse(
        status_code=status,
        content={
            "error": {"code": code, "message": message, "details": details or {}},
            "request_id": request.state.request_id,
        },
    )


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


def open_database():
    return psycopg.connect(
        host=settings.db_host,
        port=settings.db_port,
        dbname=settings.db_name,
        user=settings.db_user,
        password=settings.db_password,
        connect_timeout=2,
    )


@app.get("/api/v1/health/ready")
def readiness():
    try:
        with open_database() as connection:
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


@app.post(
    "/api/v1/datasets/import",
    status_code=201,
    responses={409: {"description": "Duplicate CSV"}, 503: {"description": "Storage failure"}},
)
def upload_dataset(
    request: Request,
    file: Annotated[UploadFile | None, File()] = None,
    metadata: Annotated[str | None, Form()] = None,
    idempotency_key: Annotated[str | None, Header(pattern=r"^[A-Za-z0-9._:-]{1,128}$")] = None,
):
    raw = file.file.read(MAX_CSV_BYTES + 1) if file is not None else None
    try:
        summary = import_csv(open_database, raw, metadata, idempotency_key)
    except psycopg.Error as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error
    payload = jsonable_encoder(summary)
    code = summary["error_code"]
    if code is None:
        return payload
    status, message = IMPORT_ERRORS[code]
    return error_response(request, status, code, message, payload)


@app.get("/api/v1/imports/{attempt_id}")
def read_import_attempt(attempt_id: UUID):
    try:
        summary = get_attempt(open_database, attempt_id)
    except psycopg.Error as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error
    if summary is None:
        raise HTTPException(status_code=404, detail="Import attempt not found")
    return summary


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
        return error_response(request, error.status, error.code, str(error))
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
        return error_response(request, error.status, error.code, str(error))
    except psycopg.Error as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error
