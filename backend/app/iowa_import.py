"""Stream the optional Iowa profile into an atomic PostgreSQL snapshot."""

import csv
import hashlib
import re
import struct
from contextlib import contextmanager
from datetime import date
from decimal import Decimal, InvalidOperation
from io import TextIOWrapper
from time import perf_counter
from uuid import uuid4
from zipfile import BadZipFile, ZipFile
from zlib import error as DeflateError

from psycopg.types.json import Jsonb

LIMIT_BYTES = 700 * 1024**2
LIMIT_EXPANDED_BYTES = 4 * 1024**3
LIMIT_ROWS = 16_000_000
REQUIRED = (
    "invoice_id",
    "ordered_on",
    "county_fips_code",
    "item_no",
    "store_no",
    "sales_bottles",
    "sales_dollars",
)
IDENTITY = re.compile(r"[A-Za-z0-9][A-Za-z0-9_. -]{0,79}")
COUNTY = re.compile(r"19[0-9]{3}")
MEMBER = re.compile(r"[A-Za-z0-9_.-]{1,160}\.csv", re.IGNORECASE)


class IowaInput(ValueError):
    def __init__(self, code, message, *, status=422, row=None, member=None):
        super().__init__(message)
        self.code = code
        self.status = status
        self.details = {
            key: value for key, value in {"row": row, "member": member}.items() if value is not None
        }


def input_identity(file, expected):
    size = file.seek(0, 2)
    if not 0 < size <= LIMIT_BYTES:
        raise IowaInput("IowaUploadSize", "Upload must be between 1 byte and 700 MiB", status=413)
    file.seek(0)
    digest = hashlib.file_digest(file, "sha256").hexdigest()
    file.seek(0)
    if expected is not None and expected != digest:
        raise IowaInput("IowaHashMismatch", "Upload SHA-256 differs from expected value")
    return size, digest


@contextmanager
def csv_streams(file):
    zip_header = file.read(4).startswith(b"PK")
    file.seek(0)
    if not zip_header:
        stream = TextIOWrapper(file, encoding="utf-8-sig", newline="")
        try:
            yield ((1, stream),)
        finally:
            stream.detach()
        return
    size = file.seek(0, 2)
    file.seek(max(0, size - 65557))
    tail = file.read()
    offset = tail.rfind(b"PK\x05\x06")
    if offset < 0 or len(tail) - offset < 22:
        raise IowaInput("IowaUnreadableFile", "ZIP central directory is missing")
    _, disk, directory_disk, local_count, total_count, directory_size, _, comment = (
        struct.unpack_from("<4s4H2LH", tail, offset)
    )
    if (
        disk
        or directory_disk
        or local_count != total_count
        or not 0 < total_count <= 32
        or directory_size > 1024**2
        or offset + 22 + comment != len(tail)
    ):
        raise IowaInput("IowaArchiveBudget", "ZIP central directory violates archive limits")
    with ZipFile(file) as archive:
        entries = archive.infolist()
        sizes = sum(item.file_size for item in entries)
        if not 0 < len(entries) <= 32 or sizes > LIMIT_EXPANDED_BYTES:
            raise IowaInput("IowaArchiveBudget", "ZIP member count or expansion budget exceeded")
        if len({entry.filename.casefold() for entry in entries}) != len(entries):
            raise IowaInput("IowaZipMember", "Duplicate ZIP member name")
        for item in entries:
            if not MEMBER.fullmatch(item.filename) or item.flag_bits & 1:
                raise IowaInput("IowaZipMember", "ZIP must contain plain, root-level CSV files")
            if item.file_size > max(1, item.compress_size) * 200:
                raise IowaInput("IowaArchiveBudget", "Suspicious ZIP expansion ratio")

        def streams():
            for index, item in enumerate(entries, start=1):
                with (
                    archive.open(item) as raw,
                    TextIOWrapper(raw, encoding="utf-8-sig", newline="") as stream,
                ):
                    yield index, stream

        yield streams()


def normalized(values):
    invoice, timestamp, county, sku, store, bottles, dollars = values
    dt = date.fromisoformat(timestamp)
    if timestamp != dt.isoformat() or dt.year < 2012:
        raise ValueError("Expected the order date as YYYY-MM-DD from 2012 onward")
    if date(2025, 9, 1) <= dt < date(2026, 1, 1):
        raise IowaInput("IowaQuarantinedMonth", "September through December 2025 is quarantined")
    if not all(IDENTITY.fullmatch(value) for value in (invoice, sku, store)):
        raise ValueError("An invoice, SKU or store identifier is missing or invalid")
    if len(county) > 24:
        raise ValueError("Invalid county code length")
    region = county or None
    units, value = Decimal(bottles), Decimal(dollars)
    if not units.is_finite() or not value.is_finite():
        raise ValueError("Quantity and sales must be finite numbers")
    if abs(units) > 10**9 or abs(value) > 10**12:
        raise ValueError("Quantity or sales is outside the accepted range")
    cents = value * 100
    if units != units.to_integral_value() or cents != cents.to_integral_value():
        raise ValueError("Sales require whole bottles and USD cents")
    return invoice, dt, region, sku, store, int(units), int(cents)


def rows(file):
    count = 0
    try:
        with csv_streams(file) as streams:
            for member, stream in streams:
                reader = csv.reader(stream, strict=True)
                header = next(reader, [])
                if len(set(header)) != len(header) or not set(REQUIRED) <= set(header):
                    raise IowaInput(
                        "IowaCsvHeader", "Iowa export columns are required", member=member
                    )
                positions = [header.index(name) for name in REQUIRED]
                for number, row in enumerate(reader, start=2):
                    count += 1
                    if count > LIMIT_ROWS:
                        raise IowaInput("IowaRowBudget", "Maximum of 16 million rows per import")
                    if len(row) != len(header):
                        raise IowaInput(
                            "IowaCsvRow",
                            "CSV row length differs from header",
                            row=number,
                            member=member,
                        )
                    try:
                        yield normalized(tuple(row[pos].strip() for pos in positions))
                    except IowaInput as error:
                        raise IowaInput(error.code, str(error), row=number, member=member) from None
                    except (ValueError, InvalidOperation):
                        raise IowaInput(
                            "IowaCsvRow",
                            "Invalid date, identity, quantity or USD amount",
                            row=number,
                            member=member,
                        ) from None
    except (BadZipFile, DeflateError, EOFError, UnicodeError, csv.Error, RuntimeError):
        raise IowaInput("IowaUnreadableFile", "Archive or UTF-8 CSV cannot be read") from None


def import_dataset(connection, file, name, version, expected_sha256=None):
    started = perf_counter()
    size, digest = input_identity(file, expected_sha256)
    dataset_id = uuid4()
    with connection.transaction():
        if connection.execute("SELECT 1 FROM iowa_dataset WHERE sha256 = %s", (digest,)).fetchone():
            raise IowaInput("IowaDuplicateDataset", "This Iowa upload already exists", status=409)
        connection.execute(
            """CREATE TEMP TABLE iowa_input (
                invoice_id text NOT NULL, ordered_on date NOT NULL, county_fips text,
                sku text NOT NULL, store_id text NOT NULL,
                bottles bigint NOT NULL, cents bigint NOT NULL
            ) ON COMMIT DROP"""
        )
        with connection.cursor().copy("COPY iowa_input FROM STDIN") as copy:
            for row in rows(file):
                copy.write_row(row)
        count = connection.execute("SELECT count(*) FROM iowa_input").fetchone()[0]
        connection.execute("CREATE INDEX ON iowa_input (invoice_id)")
        conflict = connection.execute(
            """SELECT 1 FROM iowa_input GROUP BY invoice_id
               HAVING count(DISTINCT (ordered_on, county_fips, sku, store_id, bottles, cents)) > 1
               LIMIT 1"""
        ).fetchone()
        if conflict:
            raise IowaInput("IowaConflictingIdentity", "An invoice ID has conflicting records")
        connection.execute(
            """CREATE TEMP TABLE iowa_unique ON COMMIT DROP AS
               SELECT DISTINCT ON (invoice_id) * FROM iowa_input ORDER BY invoice_id"""
        )
        distinct, positive, missing, first, last = connection.execute(
            """SELECT count(*), count(*) FILTER (WHERE positive),
                      count(*) FILTER (WHERE positive AND
                          (county_fips IS NULL OR county_fips !~ '^19[0-9]{3}$')),
                      date_trunc('month', min(ordered_on) FILTER (WHERE positive))::date,
                      date_trunc('month', max(ordered_on) FILTER (WHERE positive))::date
               FROM (
                   SELECT *, cents > 0 AND bottles > 0 AS positive
                   FROM iowa_unique
               ) AS staged"""
        ).fetchone()
        if positive == 0:
            raise IowaInput("IowaEmptyDataset", "No positive gross sales in this upload")
        statistics = {
            "raw_rows": count,
            "exact_duplicates": count - distinct,
            "nonpositive_rows": distinct - positive,
            "accepted_rows": positive,
            "unknown_county_rows": missing,
        }
        inserted = connection.execute(
            """INSERT INTO iowa_dataset
               (id, name, source_version, sha256, source_bytes, first_month, last_month, statistics)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
               ON CONFLICT (sha256) DO NOTHING RETURNING id""",
            (dataset_id, name, version, digest, size, first, last, Jsonb(statistics)),
        ).fetchone()
        if not inserted:
            raise IowaInput("IowaDuplicateDataset", "This Iowa upload already exists", status=409)
        connection.execute(
            """INSERT INTO iowa_sale
               SELECT %s, invoice_id, ordered_on,
                      CASE WHEN county_fips ~ '^19[0-9]{3}$' THEN county_fips END,
                      sku, store_id, bottles, cents
               FROM iowa_unique WHERE bottles > 0 AND cents > 0""",
            (dataset_id,),
        )
        aggregation = perf_counter()
        connection.execute(
            """INSERT INTO iowa_month
               SELECT %s, CASE WHEN GROUPING(county_fips)=0 THEN 'region'
                               WHEN GROUPING(sku)=0 THEN 'product'
                               WHEN GROUPING(store_id)=0 THEN 'customer' ELSE 'company' END,
                          coalesce(county_fips, sku, store_id, 'iowa_wholesaler'),
                          date_trunc('month', ordered_on)::date, sum(cents), sum(bottles)
               FROM iowa_sale WHERE dataset_id = %s
               GROUP BY date_trunc('month', ordered_on)::date,
                        GROUPING SETS ((),(county_fips),(sku),(store_id))
               HAVING GROUPING(county_fips)=1 OR county_fips IS NOT NULL""",
            (dataset_id, dataset_id),
        )
        statistics["aggregation_seconds"] = round(perf_counter() - aggregation, 3)
        statistics["import_seconds"] = round(perf_counter() - started, 3)
        connection.execute(
            "UPDATE iowa_dataset SET statistics = %s WHERE id = %s", (Jsonb(statistics), dataset_id)
        )
    return {
        "id": dataset_id,
        "profile_id": "iowa-class-e",
        "name": name,
        "source_version": version,
        "sha256": digest,
        "source_bytes": size,
        "first_month": first,
        "last_month": last,
        "statistics": statistics,
    }
