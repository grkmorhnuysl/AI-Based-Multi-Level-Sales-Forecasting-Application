"""Submit the isolated multiyear import and measure verified monthly coverage."""

import argparse
import http.client
import json
from pathlib import Path
from decimal import Decimal
from time import perf_counter
from urllib.parse import urlencode


def json_response(connection, expected):
    response = connection.getresponse()
    body = json.load(response)
    if response.status != expected:
        raise ValueError(f"Unexpected API status {response.status}: {body.get('error', {})}")
    return body


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", type=int)
    parser.add_argument("archive", type=Path)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("historical_source_evidence", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--lookup", action="store_true")
    parser.add_argument("--recorded-import-seconds", type=float)
    args = parser.parse_args()
    receipt = json.loads(args.receipt.read_text(encoding="utf-8"))
    connection = http.client.HTTPConnection("127.0.0.1", args.port, timeout=900)
    params = urlencode({
        "name": "Final validation development-only Iowa 2019-2020",
        "version": "official-raw-seven-field-projection",
        "sha256": receipt["sha256"],
    })
    started = perf_counter()
    try:
        if args.lookup:
            connection.request("GET", "/api/v1/iowa/datasets")
            snapshots = json_response(connection, 200)["items"]
            data = next(item for item in snapshots if item["sha256"] == receipt["sha256"])
            elapsed = args.recorded_import_seconds
        else:
            with args.archive.open("rb") as file:
                connection.request(
                    "POST", "/api/v1/iowa/datasets/import?" + params, file,
                    headers={"Content-Length": str(receipt["source_bytes"]),
                             "Content-Type": "application/octet-stream"},
                )
                data = json_response(connection, 201)
            elapsed = perf_counter() - started
        connection.request("GET", f"/api/v1/iowa/datasets/{data['id']}/history?scope=company")
        history = json_response(connection, 200)
    finally:
        connection.close()
    expected_months = [f"{year}-{month:02}-01" for year in (2019, 2020) for month in range(1, 13)]
    assert data["statistics"]["raw_rows"] == receipt["expected_rows"], data
    recorded = json.loads(args.historical_source_evidence.read_text(encoding="utf-8"))["years"]
    years = [recorded[year] for year in ("2019", "2020")]
    assert data["statistics"]["exact_duplicates"] == sum(
        y["identical_duplicate_invoice_lines"] for y in years
    ), data
    assert data["statistics"]["accepted_rows"] == sum(y["gross_positive_lines"] for y in years)
    assert data["sha256"] == receipt["sha256"]
    assert [row["month"] for row in history["items"]] == expected_months, history
    assert history["currency"] == "USD"
    reference_totals = {month: value for year in years
                        for month, value in year["monthly_gross_usd"].items()}
    for row in history["items"]:
        expected = Decimal(str(reference_totals[row["month"][:7]]))
        actual = Decimal(str(row["revenue"]))
        assert abs(actual - expected) < Decimal("0.011"), row
    result = receipt | {
        "import_http_seconds": round(elapsed, 3) if elapsed is not None else None,
        "verified_existing_import_by_hash": args.lookup, "statistics": data["statistics"],
        "monthly_company_usd_matches_historical_reference": True,
        "months_returned": len(history["items"]), "first_month": expected_months[0],
        "last_month": expected_months[-1], "currency": history["currency"],
        "model_fitting_performed": False,
    }
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
