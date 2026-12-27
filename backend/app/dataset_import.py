# Hazır ve yüklenen CSV dosyalarının ortak giriş noktası. Doğrulama, yinelenen istekler ve
# kalıcı kayıt burada birleşir.
"""Validate and persist a canonical upload as one dataset snapshot."""

import csv
import hashlib
import io
import json
import re
from collections.abc import Callable
from dataclasses import asdict
from datetime import date
from typing import Annotated, Literal

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, JsonValue, ValidationError, model_validator

from app.canonical_csv import MAX_REPORTED_ISSUES, CsvIssue, CsvValidation, validate_canonical_csv

MAX_CSV_BYTES = 128 * 1024 * 1024
Hash = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
Month = Annotated[str, Field(pattern=re.compile(r"^(?!0000)[0-9]{4}-(0[1-9]|1[0-2])$"))]
Connect = Callable[[], psycopg.Connection]


class MetadataModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_max_length=2048)


class Source(MetadataModel):
    kind: Literal["synthetic", "generic", "uci"]
    raw_sha256: Hash | None = None
    url: str | None = None
    citation: str | None = None
    license: str | None = None
    adapter_version: str | None = None
    exclusion_manifest: JsonValue = None
    series_source_id: Annotated[str, Field(pattern=r"^[a-zA-Z0-9_.-]{1,128}$")] | None = None


class Coverage(MetadataModel):
    complete_months: list[Month]
    partial_months: list[Month]
    unknown_months: list[Month]
    partial_complete_through: dict[Month, date] = Field(default_factory=dict)

    @model_validator(mode="after")
    def distinct_months(self):
        months = self.complete_months + self.partial_months + self.unknown_months
        if len(months) != len(set(months)):
            raise ValueError("Coverage months must be distinct")
        for month, through in self.partial_complete_through.items():
            if month not in self.partial_months or through.isoformat()[:7] != month:
                raise ValueError("Partial coverage date must belong to its declared partial month")
        return self


class Metadata(MetadataModel):
    schema_version: Literal["1"]
    policy_version: Literal["positive-sales-gbp-v1"]
    canonical_sha256: Hash
    currency: Literal["GBP"]
    date_convention: Literal["source-local-calendar-date"]
    source: Source
    coverage: Coverage


SUMMARY_COLUMNS = """
    id, dataset_id, canonical_sha256, total_count, valid_count,
    total_count - valid_count AS invalid_count, issue_count, committed_count, issues, error_code
"""


def get_attempt(connect: Connect, attempt_id):
    with connect() as connection, connection.cursor(row_factory=dict_row) as cursor:
        return cursor.execute(
            f"SELECT {SUMMARY_COLUMNS} FROM import_attempt WHERE id = %s", (attempt_id,)
        ).fetchone()


def _save_attempt(connection, digest, validation, *, code=None, dataset_id=None):
    issues = []
    for issue in validation.issues:
        data = asdict(issue)
        for field in ("field", "source_sheet", "source_row"):
            value = data[field]
            if value is not None:
                data[field] = value.replace("\x00", "")[:256]
        issues.append(data)
    with connection.cursor(row_factory=dict_row) as cursor:
        return cursor.execute(
            f"""
            INSERT INTO import_attempt (
                dataset_id, canonical_sha256, total_count, valid_count, issue_count,
                committed_count, issues, error_code
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING {SUMMARY_COLUMNS}
            """,
            (
                dataset_id,
                digest,
                validation.total_count,
                validation.valid_count,
                validation.issue_count,
                validation.valid_count if code is None else 0,
                Jsonb(issues),
                code,
            ),
        ).fetchone()


def _reject(connect, digest, *issues):
    with connect() as connection:
        validation = CsvValidation(0, 0, len(issues), issues)
        return _save_attempt(connection, digest, validation, code="ValidationFailure")


def _claim_key(connection, key, metadata):
    payload = metadata.model_dump(mode="json")
    if not metadata.coverage.partial_complete_through:
        payload["coverage"].pop("partial_complete_through")
    if metadata.source.series_source_id is None:
        payload["source"].pop("series_source_id")
    normalized = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    fingerprint = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    inserted = connection.execute(
        """
        INSERT INTO import_idempotency_key (key, request_sha256) VALUES (%s, %s)
        ON CONFLICT (owner_id, key) DO NOTHING RETURNING request_sha256
        """,
        (key, fingerprint),
    ).fetchone()
    if inserted is not None:
        return True
    stored = connection.execute(
        "SELECT request_sha256 FROM import_idempotency_key WHERE key = %s", (key,)
    ).fetchone()
    return stored[0] == fingerprint


# Veri seti ve satış satırlarını aynı işlemde tut. Kısmi veri görünmemeli.
def _insert_snapshot(connection, raw, metadata, validation, idempotency_key):
    digest = metadata.canonical_sha256
    if idempotency_key is not None and not _claim_key(connection, idempotency_key, metadata):
        return _save_attempt(connection, digest, validation, code="IdempotencyConflict")
    inserted = connection.execute(
        """
        INSERT INTO dataset (
            canonical_sha256, raw_sha256, schema_version, policy_version, currency,
            date_convention, source, coverage
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (owner_id, canonical_sha256) DO NOTHING RETURNING id
        """,
        (
            digest,
            metadata.source.raw_sha256,
            metadata.schema_version,
            metadata.policy_version,
            metadata.currency,
            metadata.date_convention,
            Jsonb(metadata.source.model_dump()),
            Jsonb(metadata.coverage.model_dump(mode="json", exclude_defaults=True)),
        ),
    ).fetchone()
    if inserted is None:
        dataset_id = connection.execute(
            "SELECT id FROM dataset WHERE canonical_sha256 = %s", (digest,)
        ).fetchone()[0]
        return _save_attempt(
            connection, digest, validation, code="DuplicateImport", dataset_id=dataset_id
        )

    dataset_id = inserted[0]
    # PostgreSQL disallows COPY FROM into RLS tables. Stage only in this transaction.
    connection.execute(
        "CREATE TEMP TABLE sale_upload (LIKE sale INCLUDING DEFAULTS) ON COMMIT DROP"
    )
    with (
        io.TextIOWrapper(io.BytesIO(raw), encoding="utf-8-sig", newline="") as stream,
        connection.cursor() as cursor,
        cursor.copy(
            """
            COPY sale_upload (
                dataset_id, sale_date, invoice_no, product_id, customer_id, country,
                quantity, unit_price, revenue, source_sheet, source_row, description
            ) FROM STDIN
            """
        ) as copy,
    ):
        rows = csv.reader(stream, strict=True)
        next(rows)
        for (
            date,
            invoice,
            product,
            customer,
            country,
            qty,
            price,
            revenue,
            sheet,
            row,
            desc,
        ) in rows:
            copy.write_row(
                (
                    dataset_id,
                    date,
                    invoice.strip(),
                    product.strip(),
                    customer.strip() or None,
                    country.strip() or None,
                    int(qty),
                    price,
                    revenue,
                    sheet.strip(),
                    int(row),
                    desc.strip() or None,
                )
            )
    connection.execute("INSERT INTO sale SELECT * FROM sale_upload")
    return _save_attempt(connection, digest, validation, dataset_id=dataset_id)


# Boyut, içerik ve üst veriyi doğrula. Tekrarlanan istek anahtarını içerik eşleşmesiyle birlikte
# değerlendir.
# BÖLÜM | CSV YÜKLEME
# CSV içeriğini ve veri açıklamasını doğrular.
# Aynı veri daha önce yüklendiyse ikinci bir kopya yerine mevcut veri setinin kimliğini bildirir.
def import_csv(
    connect: Connect,
    raw: bytes | None,
    metadata_json: str | None,
    idempotency_key: str | None = None,
):
    if raw is None:
        return _reject(connect, None, CsvIssue(1, "file", "CSV file is required", None, None))
    if len(raw) > MAX_CSV_BYTES:
        return _reject(
            connect,
            None,
            CsvIssue(1, "file", "CSV exceeds the 128 MiB limit", None, None, "FileTooLarge"),
        )

    digest = hashlib.sha256(raw).hexdigest()
    try:
        metadata = Metadata.model_validate_json(metadata_json or "")
    except ValidationError as error:
        issues = [
            CsvIssue(
                1,
                ".".join(("metadata", *map(str, entry["loc"]))),
                "Invalid metadata value",
                None,
                None,
                entry["type"],
            )
            for entry in error.errors(include_input=False, include_context=False, include_url=False)
        ]
        with connect() as connection:
            validation = CsvValidation(0, 0, len(issues), tuple(issues[:MAX_REPORTED_ISSUES]))
            return _save_attempt(connection, digest, validation, code="ValidationFailure")
    if re.search(r"(?<!\\)(?:\\\\)*\\u0000", metadata.model_dump_json()):
        return _reject(
            connect, digest, CsvIssue(1, "metadata", "NUL characters are not allowed", None, None)
        )
    if metadata.canonical_sha256 != digest:
        return _reject(
            connect,
            digest,
            CsvIssue(1, "metadata.canonical_sha256", "SHA-256 does not match file", None, None),
        )

    validation = validate_canonical_csv(raw)
    if not validation.accepted:
        with connect() as connection:
            return _save_attempt(connection, digest, validation, code="ValidationFailure")
    try:
        with connect() as connection:
            return _insert_snapshot(connection, raw, metadata, validation, idempotency_key)
    except psycopg.Error:
        # The snapshot transaction has rolled back. Write the failure on a fresh connection.
        with connect() as connection:
            return _save_attempt(connection, digest, validation, code="StorageFailure")
