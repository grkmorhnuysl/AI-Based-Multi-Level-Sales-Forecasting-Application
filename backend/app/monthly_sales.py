# Satış ekranı için PostgreSQL satırlarını kapsam ve ay bazında toplar. Kapsam dışı aylar ile
# sıfırları ayırır.
"""Monthly actuals and cutoff-based series eligibility."""

import re
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

from psycopg import sql

DIMENSIONS = {"country": "country", "product": "product_id", "customer": "customer_id"}
TARGETS = {"revenue", "quantity"}
REQUIRED_MONTHS = 12
REQUIRED_NONZERO_MONTHS = 6


class SeriesError(ValueError):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code


def month_date(value: str) -> date:
    if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])-01", value):
        raise SeriesError(400, "InvalidFilter", "Expected a YYYY-MM-01 month boundary")
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise SeriesError(400, "InvalidFilter", "Expected a valid month boundary") from error


def validate_selection(scope, target, entity_id, unknown=False):
    if target not in TARGETS or scope not in {"company", *DIMENSIONS}:
        raise SeriesError(400, "InvalidFilter", "Unknown scope or target")
    if unknown:
        if scope not in {"country", "customer"} or entity_id is not None:
            raise SeriesError(400, "InvalidFilter", "Unknown bucket requires country or customer")
    elif (scope == "company" and entity_id is not None) or (
        scope != "company" and (not entity_id or not entity_id.strip() or "\x00" in entity_id)
    ):
        raise SeriesError(400, "InvalidFilter", "Invalid entity_id for this scope")


def _dataset(connection, dataset_id):
    row = connection.execute(
        "SELECT coverage, currency FROM dataset WHERE id = %s", (dataset_id,)
    ).fetchone()
    if row is None:
        raise SeriesError(404, "NotFound", "Dataset not found")
    return row


def require_entity(connection, dataset_id, scope, entity_id, through=None):
    column = sql.Identifier(DIMENSIONS[scope])
    boundary = sql.SQL("") if through is None else sql.SQL(" AND sale_date <= %s")
    args = (dataset_id,) if through is None else (dataset_id, through)
    base = sql.SQL("SELECT 1 FROM sale WHERE dataset_id = %s") + boundary
    supported, exists = connection.execute(
        sql.SQL("SELECT EXISTS({} AND {} IS NOT NULL), EXISTS({} AND {} = %s)").format(
            base, column, base, column
        ),
        (*args, *args, entity_id),
    ).fetchone()
    if not supported:
        raise SeriesError(404, "UnsupportedDimension", "Dataset has no values for this scope")
    if not exists:
        raise SeriesError(404, "UnknownEntity", "Entity is absent from this dataset or cutoff")


def _aggregate(connection, dataset_id, scope, target, entity_id, unknown, start, through):
    column = sql.Identifier(target)
    conditions = [sql.SQL("dataset_id = %s"), sql.SQL("sale_date <= %s")]
    args = [dataset_id, through]
    if start is not None:
        conditions.append(sql.SQL("sale_date >= %s"))
        args.append(start)
    if scope != "company":
        dimension = sql.Identifier(DIMENSIONS[scope])
        if unknown:
            conditions.append(sql.SQL("{} IS NULL").format(dimension))
        else:
            conditions.append(sql.SQL("{} = %s").format(dimension))
            args.append(entity_id)

    return {
        month: (actual, missing_country, missing_customer)
        for month, actual, missing_country, missing_customer in connection.execute(
            sql.SQL(
                """
                SELECT date_trunc('month', sale_date::timestamp)::date,
                       sum({target}),
                       sum({target}) FILTER (WHERE country IS NULL),
                       sum({target}) FILTER (WHERE customer_id IS NULL)
                FROM sale WHERE {conditions} GROUP BY 1 ORDER BY 1
                """
            ).format(target=column, conditions=sql.SQL(" AND ").join(conditions)),
            args,
        )
    }


def _month_key(month):
    return month.isoformat()[:7]


def _month_range(start, end):
    for index in range(start.year * 12 + start.month - 1, end.year * 12 + end.month - 1):
        year, month = divmod(index, 12)
        yield date(year, month + 1, 1)


def _value(total, coverage, target):
    if total is None and coverage != "complete":
        return None
    return format(total or Decimal(0), ".4f" if target == "revenue" else ".0f")


# BÖLÜM | SATIŞ GEÇMİŞİ
# Satışları ay bazında toplar.
# Tam bir ayda satış yoksa sıfır döndürür, eksik bir ayda kayıt yoksa değeri bilinmiyor olarak bırakır.
def monthly_history(connection, dataset_id, scope, target, entity_id, unknown, start, end):
    validate_selection(scope, target, entity_id, unknown)
    if start >= end:
        raise SeriesError(400, "InvalidFilter", "start must precede end")
    coverage, currency = _dataset(connection, dataset_id)
    if entity_id is not None:
        require_entity(connection, dataset_id, scope, entity_id)

    totals = _aggregate(
        connection, dataset_id, scope, target, entity_id, unknown, start, end - timedelta(days=1)
    )
    complete = set(coverage["complete_months"])
    partial = set(coverage["partial_months"])
    points = []
    for month in _month_range(start, end):
        key = _month_key(month)
        status = "complete" if key in complete else "partial" if key in partial else "unknown"
        actual, missing_country, missing_customer = totals.get(month, (None, None, None))
        point = {"month": month, "coverage": status, "actual": _value(actual, status, target)}
        if scope == "company":
            # A present company total proves the subtotal for a dimension with no null rows is zero.
            subtotal_status = "complete" if actual is not None else status
            point["unattributed"] = {
                "country": _value(missing_country, subtotal_status, target),
                "customer": _value(missing_customer, subtotal_status, target),
            }
        points.append(point)
    return {"target": target, "currency": currency, "points": points}


# BÖLÜM | VERİ YETERLİLİĞİ
# Eğitim tarihine kadar tam ayları ve satış görülen ayları ayrı sayar.
# Asgari sayılara ulaşılamazsa hangi koşulun eksik olduğunu bildirir.
def monthly_eligibility(connection, dataset_id, scope, target, entity_id, cutoff):
    validate_selection(scope, target, entity_id)
    coverage, _ = _dataset(connection, dataset_id)
    through = cutoff.replace(day=monthrange(cutoff.year, cutoff.month)[1])
    if entity_id is not None:
        require_entity(connection, dataset_id, scope, entity_id, through)
    totals = _aggregate(connection, dataset_id, scope, target, entity_id, False, None, through)
    first = min(totals, default=None)
    complete = [
        date.fromisoformat(month + "-01")
        for month in coverage["complete_months"]
        if first is not None and _month_key(first) <= month <= _month_key(cutoff)
    ]
    covered = len(complete)
    nonzero = sum(month in totals for month in complete)
    reasons = []
    if covered < REQUIRED_MONTHS:
        reasons.append("InsufficientCoveredMonths")
    if nonzero < REQUIRED_NONZERO_MONTHS:
        reasons.append("InsufficientNonzeroMonths")
    return {
        "eligible": not reasons,
        "reasons": reasons,
        "cutoff": cutoff,
        "first_observed_month": first,
        "covered_months": covered,
        "nonzero_months": nonzero,
        "required_covered_months": REQUIRED_MONTHS,
        "required_nonzero_months": REQUIRED_NONZERO_MONTHS,
    }


def series_coverage(connection, dataset_id, scope, cutoff):
    if scope not in {"company", *DIMENSIONS}:
        raise SeriesError(400, "InvalidFilter", "Unknown scope")
    coverage, _ = _dataset(connection, dataset_id)
    complete = sorted(month for month in coverage["complete_months"] if month <= _month_key(cutoff))
    through = cutoff.replace(day=monthrange(cutoff.year, cutoff.month)[1])
    dimension = (
        sql.SQL("'company'::text") if scope == "company" else sql.Identifier(DIMENSIONS[scope])
    )
    observed, eligible, short_covered, short_nonzero, missing_rows = connection.execute(
        sql.SQL(
            """
            WITH by_month AS (
                SELECT {dimension} AS entity, to_char(sale_date, 'YYYY-MM') AS month,
                       count(*) AS rows
                FROM sale WHERE dataset_id = %s AND sale_date <= %s GROUP BY 1, 2
            ), by_entity AS (
                SELECT entity, min(month) AS first_month, sum(rows) AS rows,
                       count(*) FILTER (WHERE month = ANY(%s)) AS nonzero
                FROM by_month GROUP BY entity
            ), eligibility AS (
                SELECT entity, rows, nonzero, (
                    SELECT count(*) FROM unnest(%s::text[]) AS month WHERE month >= first_month
                ) AS covered FROM by_entity
            )
            SELECT count(entity), count(entity) FILTER (WHERE covered >= %s AND nonzero >= %s),
                   count(entity) FILTER (WHERE covered < %s),
                   count(entity) FILTER (WHERE nonzero < %s),
                   coalesce(sum(rows) FILTER (WHERE entity IS NULL), 0)::bigint
            FROM eligibility
            """
        ).format(dimension=dimension),
        (
            dataset_id,
            through,
            complete,
            complete,
            REQUIRED_MONTHS,
            REQUIRED_NONZERO_MONTHS,
            REQUIRED_MONTHS,
            REQUIRED_NONZERO_MONTHS,
        ),
    ).fetchone()
    return {
        "scope": scope,
        "cutoff": cutoff,
        "observed_series": observed,
        "eligible_series": eligible,
        "insufficient_covered_months": short_covered,
        "insufficient_nonzero_months": short_nonzero,
        "missing_identifier_rows": missing_rows,
        "required_covered_months": REQUIRED_MONTHS,
        "required_nonzero_months": REQUIRED_NONZERO_MONTHS,
    }


def list_entities(connection, dataset_id, scope, query, offset, limit):
    if scope not in DIMENSIONS:
        raise SeriesError(400, "InvalidFilter", "Expected country, product or customer scope")
    if not 0 <= offset <= 2**63 - 1 or not 1 <= limit <= 100 or "\x00" in query or len(query) > 256:
        raise SeriesError(400, "InvalidFilter", "Invalid entity search or pagination")
    _dataset(connection, dataset_id)
    column = sql.Identifier(DIMENSIONS[scope])
    total, items = connection.execute(
        sql.SQL(
            """
            WITH matches AS (
                SELECT DISTINCT {column} AS entity_id FROM sale
                WHERE dataset_id = %s AND {column} IS NOT NULL
                  AND (%s = '' OR strpos(lower({column}), lower(%s)) > 0)
            ), page AS (
                SELECT entity_id, entity_id AS label FROM matches
                ORDER BY entity_id LIMIT %s OFFSET %s
            )
            SELECT (SELECT count(*) FROM matches),
                   COALESCE(jsonb_agg(to_jsonb(page) ORDER BY entity_id), '[]'::jsonb)
            FROM page
            """
        ).format(column=column),
        (dataset_id, query, query, limit, offset),
    ).fetchone()
    return {"items": items, "offset": offset, "limit": limit, "total": total}
