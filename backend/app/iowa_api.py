"""Opt-in Iowa API. Existing GBP routes keep their established contracts."""

from contextlib import contextmanager
from datetime import date
from tempfile import TemporaryFile
from typing import Annotated, Literal
from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator
from starlette.concurrency import run_in_threadpool
from starlette.requests import ClientDisconnect

from app import iowa_service as service
from app.iowa_import import LIMIT_BYTES, IowaInput, import_dataset

Scope = Literal["company", "region", "product", "customer"]
Hash = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
County = Annotated[str, Field(pattern=r"^19[0-9]{3}$")]
Short = Annotated[str, Field(min_length=1, max_length=120)]
Entity = Annotated[str, Field(min_length=1, max_length=80)]


class IowaRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, str_strip_whitespace=True)


class Training(IowaRequest):
    dataset_id: UUID
    scope: Scope
    origin: date
    method: Literal["naive", "seasonal_naive", "phase5"] = "seasonal_naive"

    @model_validator(mode="after")
    def monthly_origin(self):
        if self.origin.day != 1 or not 2013 <= self.origin.year <= 9998:
            raise ValueError("Origin must be a month start from 2013 through 9998")
        return self


class Forecast(IowaRequest):
    model_id: UUID
    entity: Entity | None = None
    horizon: int = Field(12, ge=1, le=12, strict=True)


class ExternalObservation(IowaRequest):
    month: date
    value: float


class ExternalSnapshot(IowaRequest):
    series: Literal["CPIAUCNS", "CUUR0000SAF116", "IAUR", "MCOILWTICO", "USEPUNEWSINDXM"]
    source: Short
    version: Short
    geography: Literal["US", "US-IA"]
    published_at: date
    revised_at: date | None = None
    observations: list[ExternalObservation] = Field(min_length=1, max_length=2048)
    expected_sha256: Hash | None = None

    @model_validator(mode="after")
    def validate_vintage(self):
        known = self.revised_at or self.published_at
        dates = [row.month for row in self.observations]
        if known < self.published_at or any(day.day != 1 or day > known for day in dates):
            raise ValueError("Observation and release dates must be admissible")
        if len(set(dates)) != len(dates):
            raise ValueError("Duplicate external observation month")
        if (self.series == "IAUR") != (self.geography == "US-IA"):
            raise ValueError("Unexpected geographical scope for this series")
        if self.series.startswith(("CPI", "CUUR")) and any(
            row.value <= 0 for row in self.observations
        ):
            raise ValueError("CPI observations must be positive")
        self.observations.sort(key=lambda row: row.month)
        return self


class Scenario(IowaRequest):
    kind: Literal[
        "normal",
        "favorable_economy",
        "economic_crisis",
        "geopolitical_disruption",
        "regional_disaster",
        "custom",
    ] = "normal"
    quantity_change: float | None = Field(None, ge=-1, le=1)
    price_change: float | None = Field(None, ge=-1, le=1)
    county_fips: list[County] | None = Field(None, max_length=99)
    steps: list[Annotated[int, Field(ge=1, le=12, strict=True)]] | None = Field(
        None, min_length=1, max_length=12
    )


def routes(open_database, enabled):
    router = APIRouter(prefix="/api/v1")

    @contextmanager
    def database():
        try:
            with open_database() as connection:
                yield connection
        except psycopg.Error:
            raise HTTPException(503, detail="Database unavailable") from None

    def require_enabled():
        if not enabled():
            raise HTTPException(404, detail="Iowa profile is disabled")

    @router.get("/dataset-profiles")
    def profiles():
        result = [
            {
                "id": "online-retail-ii",
                "currency": "GBP",
                "geography": "country",
                "customer": "retail_buyer",
                "industry": "online_retail",
                "source": "https://archive.ics.uci.edu/dataset/502/online+retail+ii",
                "target": "positive_gross_revenue",
                "scopes": ["company", "country", "product", "customer"],
            }
        ]
        if enabled():
            result.append(service.PROFILE)
        return {"items": result}

    iowa = APIRouter(prefix="/iowa", dependencies=[Depends(require_enabled)])

    @iowa.get("/datasets")
    def list_datasets():
        with database() as connection:
            return {"items": service.datasets(connection), "profile": service.PROFILE}

    @iowa.post("/datasets/import", status_code=201)
    async def upload(
        request: Request,
        name: Annotated[str, Query(min_length=1, max_length=120)],
        version: Annotated[str, Query(min_length=1, max_length=120)],
        sha256: Annotated[str | None, Query(pattern=r"^[0-9a-f]{64}$")] = None,
    ):
        size = request.headers.get("content-length")
        if size is not None and (len(size) > 10 or not size.isdecimal() or int(size) > LIMIT_BYTES):
            raise IowaInput("IowaUploadSize", "Upload is over 700 MiB", status=413)
        if not name.strip() or not version.strip():
            raise IowaInput("IowaDatasetMetadata", "Name and source version are required")

        def store(file):
            with database() as connection:
                return import_dataset(connection, file, name.strip(), version.strip(), sha256)

        with TemporaryFile() as file:
            seen = 0
            try:
                async for chunk in request.stream():
                    seen += len(chunk)
                    if seen > LIMIT_BYTES:
                        raise IowaInput("IowaUploadSize", "Upload is over 700 MiB", status=413)
                    await run_in_threadpool(file.write, chunk)
            except ClientDisconnect:
                raise IowaInput("IowaUploadInterrupted", "Upload did not complete") from None
            return await run_in_threadpool(store, file)

    @iowa.get("/datasets/{dataset_id}/history")
    def historical(
        dataset_id: UUID,
        scope: Scope = "company",
        entity: Entity | None = None,
        start: date | None = None,
        end: date | None = None,
    ):
        if entity is None and scope != "company":
            raise IowaInput("IowaEntityRequired", "A series identifier is required")
        if any(
            value is not None and (value.day != 1 or not 2012 <= value.year <= 9988)
            for value in (start, end)
        ):
            raise IowaInput("IowaHistoryRange", "History dates must be month starts")
        with database() as connection:
            items = service.sales_history(
                connection, dataset_id, scope, entity or service.COMPANY, start, end
            )
            return {"items": items, "currency": "USD", "scope": scope}

    @iowa.get("/datasets/{dataset_id}/entities")
    def find_entities(
        dataset_id: UUID,
        scope: Scope,
        q: Annotated[str, Query(max_length=80)] = "",
        offset: Annotated[int, Query(ge=0, le=10000)] = 0,
    ):
        with database() as connection:
            return service.entities(connection, dataset_id, scope, q, offset)

    @iowa.post("/external-snapshots", status_code=201)
    def add_external_snapshot(body: ExternalSnapshot):
        data = body.model_dump(mode="json", exclude={"expected_sha256"})
        with database() as connection:
            checksum = service.save_snapshot(connection, data, body.expected_sha256)
            return {"sha256": checksum, "series": body.series, "version": body.version}

    @iowa.post("/training-runs", status_code=202)
    def train_model(body: Training):
        with database() as connection:
            return service.enqueue(
                connection, body.dataset_id, body.scope, body.origin, body.method
            )

    @iowa.get("/training-runs/{model_id}")
    def training_status(model_id: UUID):
        with database() as connection:
            return service.model_record(connection, model_id)

    @iowa.post("/forecast-runs", status_code=201)
    def forecast(body: Forecast):
        with database() as connection:
            return service.publish_forecast(connection, body.model_id, body.entity, body.horizon)

    @iowa.get("/forecast-runs")
    def forecast_list(dataset_id: UUID):
        with database() as connection:
            return {"items": service.forecast_index(connection, dataset_id)}

    @iowa.get("/forecast-runs/{forecast_id}")
    def forecast_detail(forecast_id: UUID):
        with database() as connection:
            return service.forecast_record(connection, forecast_id)

    @iowa.get("/forecast-runs/{forecast_id}/scenarios")
    def scenario_list(forecast_id: UUID):
        with database() as connection:
            return {"items": service.scenario_index(connection, forecast_id)}

    @iowa.post("/forecast-runs/{forecast_id}/scenarios", status_code=201)
    def scenario(forecast_id: UUID, body: Scenario):
        with database() as connection:
            return service.create_scenario(connection, forecast_id, body.model_dump())

    router.include_router(iowa)
    return router
