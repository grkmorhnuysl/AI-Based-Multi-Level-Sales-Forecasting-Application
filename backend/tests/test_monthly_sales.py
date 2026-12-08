from uuid import uuid4

from psycopg.types.json import Jsonb


def seed(database, rows, complete, partial=(), partial_through=None, source=None):
    dataset_id = database.execute(
        """
        INSERT INTO dataset (
            canonical_sha256, schema_version, policy_version, currency,
            date_convention, source, coverage
        ) VALUES (%s, '1', 'positive-sales-gbp-v1', 'GBP', 'source-local-calendar-date', %s, %s)
        RETURNING id
        """,
        (
            uuid4().hex * 2,
            Jsonb(source or {}),
            Jsonb(
                {
                    "complete_months": complete,
                    "partial_months": partial,
                    "unknown_months": [],
                    "partial_complete_through": partial_through or {},
                }
            ),
        ),
    ).fetchone()[0]
    with database.cursor() as cursor:
        cursor.executemany(
            """
            INSERT INTO sale (
                dataset_id, sale_date, invoice_no, product_id, customer_id, country,
                quantity, unit_price, revenue, source_sheet, source_row
            ) VALUES (%s, %s, 'I1', %s, %s, %s, %s, %s, %s, 'Fixture', %s)
            """,
            [(dataset_id, *row, number) for number, row in enumerate(rows, start=2)],
        )
    return dataset_id


def test_history_distinguishes_scope_totals_and_coverage(client, database):
    dataset = seed(
        database,
        [
            ("2020-01-31", "001", "C1", "UK", 2, "1.2500", "2.5000"),
            ("2020-01-31", "002", None, None, 3, "0.3333", "0.9999"),
            ("2020-04-01", "001", "C1", "UK", 1, "7.0000", "7.0000"),
        ],
        ["2020-01", "2020-02"],
        ["2020-04"],
    )
    url = f"/api/v1/datasets/{dataset}/sales"
    params = {"start": "2020-01-01", "end": "2020-05-01"}

    company = client.get(url, params=params)
    assert company.status_code == 200
    points = company.json()["points"]
    assert [(p["month"], p["coverage"], p["actual"]) for p in points] == [
        ("2020-01-01", "complete", "3.4999"),
        ("2020-02-01", "complete", "0.0000"),
        ("2020-03-01", "unknown", None),
        ("2020-04-01", "partial", "7.0000"),
    ]
    assert points[0]["unattributed"] == {"country": "0.9999", "customer": "0.9999"}
    for scope, entity in [("product", "001"), ("customer", "C1"), ("country", "UK")]:
        selected = client.get(url, params={**params, "scope": scope, "entity_id": entity})
        assert selected.status_code == 200
        assert selected.json()["points"][0]["actual"] == "2.5000"
    quantity = client.get(url, params={**params, "target": "quantity"})
    assert quantity.json()["points"][0]["actual"] == "5"
    unknown = client.get(url, params={**params, "scope": "customer", "unknown": True})
    assert unknown.json()["points"][0]["actual"] == "0.9999"
    unobserved = client.get(url, params={"start": "2020-05-01", "end": "2020-06-01"})
    assert unobserved.json()["points"] == [
        {
            "month": "2020-05-01",
            "coverage": "unknown",
            "actual": None,
            "unattributed": {"country": None, "customer": None},
        }
    ]


def test_history_reports_invalid_selection_and_missing_resources(client, database):
    dataset = seed(database, [("2020-01-01", "001", None, None, 1, "1", "1")], ["2020-01"])
    url = f"/api/v1/datasets/{dataset}/sales"
    params = {"start": "2020-01-01", "end": "2020-02-01"}
    for changes, status, code in [
        ({"end": "2020-01-01"}, 400, "InvalidFilter"),
        ({"start": "2020-01-02"}, 400, "InvalidFilter"),
        ({"target": "unsupported"}, 400, "InvalidFilter"),
        ({"entity_id": "001"}, 400, "InvalidFilter"),
        ({"scope": "customer", "entity_id": "C1"}, 404, "UnsupportedDimension"),
        ({"scope": "product", "entity_id": "002"}, 404, "UnknownEntity"),
    ]:
        response = client.get(url, params={**params, **changes})
        assert response.status_code == status
        assert response.json()["error"]["code"] == code
    missing = client.get(f"/api/v1/datasets/{uuid4()}/sales", params=params)
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "NotFound"


def test_eligibility_uses_first_observation_and_only_complete_months(client, database):
    rows = [(f"2020-{month:02d}-01", "001", "C1", "UK", 1, "1", "1") for month in range(1, 7)]
    coverage = ["2019-12", *(f"2020-{month:02d}" for month in range(1, 13))]
    future = [
        ("2021-01-01", "001", "C1", "UK", 20, "10", "200"),
        ("2021-01-01", "002", "C2", "UK", 1, "1", "1"),
    ]
    prior_dataset = seed(database, rows, coverage, ["2021-01"])
    dataset = seed(database, rows + future, coverage, ["2021-01"])
    params = {"scope": "customer", "entity_id": "C1", "cutoff": "2020-12-01"}
    url = f"/api/v1/datasets/{dataset}/eligibility"
    response = client.get(url, params=params)
    assert response.status_code == 200
    result = response.json()
    assert result["eligible"]
    assert result["first_observed_month"] == "2020-01-01"
    assert (result["covered_months"], result["nonzero_months"]) == (12, 6)
    assert (
        client.get(f"/api/v1/datasets/{prior_dataset}/eligibility", params=params).json() == result
    )
    short = client.get(url, params={**params, "cutoff": "2020-05-01"}).json()
    assert not short["eligible"]
    assert short["reasons"] == ["InsufficientCoveredMonths", "InsufficientNonzeroMonths"]
    later = client.get(url, params={**params, "cutoff": "2021-01-01"}).json()
    assert (later["covered_months"], later["nonzero_months"]) == (12, 6)
    unseen = client.get(url, params={**params, "entity_id": "C2"})
    assert unseen.status_code == 404
    assert unseen.json()["error"]["code"] == "UnknownEntity"


def test_entity_search_pagination_and_dataset_isolation(client, database):
    rows = [
        ("2020-01-01", "002", "C2", "United Kingdom", 1, "1", "1"),
        ("2020-01-01", "001", "C1", "France", 1, "1", "1"),
        ("2020-01-02", "001", None, None, 1, "1", "1"),
    ]
    dataset = seed(database, rows, ["2020-01"])
    seed(database, [("2020-01-01", "003", "C3", "Spain", 1, "1", "1")], ["2020-01"])
    endpoint = f"/api/v1/datasets/{dataset}/entities"
    product = client.get(endpoint, params={"scope": "product", "offset": 1, "limit": 1})
    assert product.status_code == 200
    assert product.json() == {
        "items": [{"entity_id": "002", "label": "002"}],
        "total": 2,
        "offset": 1,
        "limit": 1,
    }
    country = client.get(endpoint, params={"scope": "country", "query": "uNiTeD"})
    assert country.json()["items"] == [{"entity_id": "United Kingdom", "label": "United Kingdom"}]
    customers = client.get(endpoint, params={"scope": "customer"})
    assert [item["entity_id"] for item in customers.json()["items"]] == ["C1", "C2"]
    out_of_range = client.get(endpoint, params={"scope": "customer", "offset": 99})
    assert out_of_range.json()["items"] == [] and out_of_range.json()["total"] == 2
    assert client.get(endpoint, params={"scope": "country", "query": "%"}).json()["total"] == 0
    assert client.get(endpoint, params={"scope": "company"}).status_code == 400
    assert client.get(endpoint, params={"scope": "product", "limit": 101}).status_code == 400


def test_series_coverage_excludes_future_entities_and_counts_missing_identifiers(client, database):
    rows = [(f"2020-{month:02d}-01", "A", "C1", "UK", 1, "1", "1") for month in range(1, 7)]
    rows += [
        ("2020-12-01", "B", None, None, 1, "1", "1"),
        ("2021-01-01", "C", "C2", "DE", 1, "1", "1"),
    ]
    dataset = seed(database, rows, [f"2020-{month:02d}" for month in range(1, 13)])
    reply = client.get(
        f"/api/v1/datasets/{dataset}/series-coverage",
        params={"scope": "product", "cutoff": "2020-12-01"},
    )
    assert reply.status_code == 200
    body = reply.json()
    assert (
        body["eligible_series"],
        body["observed_series"],
        body["insufficient_nonzero_months"],
    ) == (1, 2, 1)
    customer = client.get(
        f"/api/v1/datasets/{dataset}/series-coverage",
        params={"scope": "customer", "cutoff": "2020-12-01"},
    ).json()
    assert (
        customer["eligible_series"],
        customer["observed_series"],
        customer["missing_identifier_rows"],
    ) == (1, 1, 1)
