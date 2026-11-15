"""Measure full import and saved-result API behavior on an isolated demo stack."""

import argparse
import hashlib
import json
import math
import platform
import time
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from uuid import uuid4

import httpx

ROOT = Path(__file__).resolve().parents[1]


def read_json(path):
    return json.loads(path.read_bytes())


def checked(response, expected):
    if response.status_code != expected:
        raise RuntimeError(
            f"{response.request.method} {response.request.url.path}: "
            f"expected {expected}, got {response.status_code}"
        )
    return response.json()


def upload(client, source, metadata):
    started = time.perf_counter()
    result = checked(
        client.post(
            "datasets/import",
            files={"file": ("sales.csv", source, "text/csv")},
            data={"metadata": json.dumps(metadata)},
        ),
        201,
    )
    return result, time.perf_counter() - started


def wait_for_run(client, path):
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        result = checked(client.get(path), 200)
        if result["status"] == "Completed":
            return result
        if result["status"] == "Failed":
            raise RuntimeError(f"{path}: {result['error_code']}")
        time.sleep(0.1)
    raise TimeoutError(path)


def series(dataset_id):
    return {"dataset_id": dataset_id, "scope": "company", "target": "revenue"}


def train(client, dataset_id):
    result = checked(
        client.post("training-runs", json={**series(dataset_id), "experiment_version": "1"}), 202
    )
    return f"training-runs/{result['id']}"


def measure_saved(client, path, expected):
    records = []
    for index in range(110):
        started = time.perf_counter()
        entry = {"phase": "warmup" if index < 10 else "measured"}
        try:
            response = client.get(path)
            entry["status"] = response.status_code
            entry["matches"] = response.is_success and response.json() == expected
        except (httpx.HTTPError, ValueError) as error:
            entry["error"] = type(error).__name__
        entry["ms"] = round((time.perf_counter() - started) * 1000, 3)
        records.append(entry)
    measured = [entry["ms"] for entry in records if entry["phase"] == "measured"]
    return {
        "p95_ms": sorted(measured)[math.ceil(len(measured) * 0.95) - 1],
        "non_matching_or_failed": sum(not entry.get("matches", False) for entry in records),
        "requests": records,
    }


def exercise(client, report):
    fixture = ROOT / "data/fixtures/company_demo.csv"
    metadata = read_json(fixture.with_suffix(".metadata.json"))
    raw = fixture.read_bytes().replace(b"DEMO2,", f"DEMO2-{uuid4()},".encode())
    metadata["canonical_sha256"] = hashlib.sha256(raw).hexdigest()
    first, _ = upload(client, BytesIO(raw), metadata)
    first_id = first["dataset_id"]
    model = wait_for_run(client, train(client, first_id))["model_ids"][0]
    created = checked(
        client.post(
            "forecast-runs",
            json={
                **series(first_id),
                "model_id": model,
                "fiscal_start": "2011-12-01",
            },
        ),
        202,
    )
    saved_path = f"forecast-runs/{created['id']}"
    original = wait_for_run(client, saved_path)
    assert len(original["points"]) == 12
    report["original_fixture_sha256"] = metadata["canonical_sha256"]

    canonical = ROOT / "data/canonical/online_retail_II.csv"
    profile = read_json(canonical.with_suffix(".profile.json"))
    metadata.update(
        canonical_sha256=profile["canonical_sha256"],
        source={"kind": "uci", "raw_sha256": profile["raw_sha256"]},
        coverage=profile["coverage"],
    )
    with canonical.open("rb") as source:
        full, seconds = upload(client, source, metadata)
    full_id = full["dataset_id"]
    details = checked(client.get(f"datasets/{full_id}"), 200)
    report["full_import"] = {
        "seconds": round(seconds, 3),
        "csv_bytes": canonical.stat().st_size,
        "raw_rows": profile["raw_rows"],
        "excluded_rows": len(profile["excluded_rows"]),
        "committed_count": full["committed_count"],
        "database_count": details["sale_count"],
        "invalid_count": full["invalid_count"],
        "canonical_sha256": full["canonical_sha256"],
    }
    assert full_id != first_id
    assert full["committed_count"] == details["sale_count"] == profile["canonical_rows"]
    assert full["canonical_sha256"] == profile["canonical_sha256"]
    assert profile["raw_rows"] == profile["canonical_rows"] + len(profile["excluded_rows"])

    training_path = train(client, full_id)
    history_path = f"datasets/{first_id}/sales?start=2009-12-01&end=2011-12-01"
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        status = checked(client.get(training_path), 200)["status"]
        if status != "Pending":
            break
        time.sleep(0.02)
    with ThreadPoolExecutor(max_workers=2) as pool:
        history_request = pool.submit(client.get, history_path)
        saved_request = pool.submit(client.get, saved_path)
        history = checked(history_request.result(), 200)
        saved = checked(saved_request.result(), 200)
    after = checked(client.get(training_path), 200)["status"]
    report["concurrent_reads"] = {
        "training_before": status,
        "training_after": after,
        "history_status": 200,
        "history_points": len(history["points"]),
        "saved_status": 200,
        "saved_unchanged": saved == original,
    }
    completed = wait_for_run(client, training_path)
    assert len(completed["model_ids"]) == 1
    unchanged = checked(client.get(saved_path), 200) == original
    report["immutable_after_new_import_and_training"] = unchanged
    assert unchanged
    report["saved_result"] = measure_saved(client, saved_path, original)
    assert report["saved_result"]["non_matching_or_failed"] == 0
    assert report["saved_result"]["p95_ms"] < 3000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base_url", help="Base URL ending with /api/v1/")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report = {"platform": platform.platform(), "python": platform.python_version()}
    try:
        with httpx.Client(base_url=args.base_url, timeout=180) as client:
            exercise(client, report)
    finally:
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
