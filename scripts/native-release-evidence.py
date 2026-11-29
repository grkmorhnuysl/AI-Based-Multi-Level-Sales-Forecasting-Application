"""Package and verify a synthetic demo using native PostgreSQL on Windows."""

import argparse
import hashlib
import json
import os
import runpy
import subprocess
import sys
import tarfile
import time
from contextlib import ExitStack, contextmanager
from pathlib import Path
from uuid import uuid4

import httpx
import psycopg

SCOPES = {"company", "country", "product", "customer"}


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write(path, document):
    with path.open("x", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(document, indent=2) + "\n")


def command(binary, *args):
    return subprocess.run([binary, *args], check=True, capture_output=True, text=True)


@contextmanager
def process(module, arguments, env, directory, tree):
    with (directory / f"{module}.log").open("ab") as output:
        helper = subprocess.Popen(
            [sys.executable, "-m", module, *arguments],
            cwd=tree,
            env=env,
            stdout=output,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        try:
            yield
        finally:
            helper.terminate()
            try:
                helper.wait(10)
            except subprocess.TimeoutExpired:
                helper.kill()
                helper.wait()


@contextmanager
def stack(client, db, models, tree, output, *, worker):
    env = {**os.environ, "POSTGRES_DB": db, "MODEL_ARTIFACT_DIR": str(models)}
    args = ("app.main:app", "--host", "127.0.0.1", "--port", "58043")
    with ExitStack() as resources:
        resources.enter_context(process("uvicorn", args, env, output, tree))
        if worker:
            resources.enter_context(process("app.worker", (), env, output, tree))
        for _ in range(60):
            try:
                if client.get("health/ready").status_code == 200:
                    break
            except httpx.ConnectError:
                pass
            time.sleep(0.2)
        else:
            raise RuntimeError("Native API did not become ready")
        yield


def request(client, path, options=None):
    response = (
        client.post(path, json=options) if options is not None else client.get(path)
    )
    response.raise_for_status()
    return response.json()


def source_runs(db):
    with psycopg.connect(dbname=db) as connection:
        return connection.execute(
            """
            SELECT DISTINCT ON (f.scope) f.id, m.training_run_id, f.dataset_id
            FROM forecast_run f
            JOIN model_version m ON m.id = f.model_id
            WHERE f.status = 'Completed' AND f.target = 'revenue'
            ORDER BY f.scope, f.created_at DESC
            """
        ).fetchall()


def restored_result(client, original):
    path = f"forecast-runs/{original['id']}"
    if request(client, path) != original:
        raise ValueError(f"Saved response changed after restore: {original['scope']}")
    fields = ("dataset_id", "model_id", "scope", "target", "entity_id", "fiscal_start")
    started = request(client, "forecast-runs", {key: original[key] for key in fields})
    for _ in range(80):
        result = request(client, f"forecast-runs/{started['id']}")
        if result["status"] == "Completed":
            break
        if result["status"] == "Failed":
            raise ValueError(f"Restored model failed: {original['scope']}")
        time.sleep(0.2)
    else:
        raise RuntimeError(f"Restored model timed out: {original['scope']}")
    if len(result["points"]) != 12 or any(
        result[k] != original[k] for k in ("points", "provenance")
    ):
        raise ValueError(f"Restored model predictions changed: {original['scope']}")


def run(args):
    output, tree, models, binaries = (
        path.resolve() for path in (args.output, args.tree, args.models, args.pg_bin)
    )
    output.mkdir()
    bundle = output / "bundle"
    bundle.mkdir()
    copy = output / "restored-models"
    copy.mkdir()
    inventory = runpy.run_path(str(tree / "scripts/compose-snapshot.py"))
    records = source_runs(args.database)
    source_datasets = {str(row[2]) for row in records}
    if len(records) != 4 or len(source_datasets) != 1:
        raise ValueError("A native demo requires four saved forecasts from one fixture")
    with httpx.Client(base_url="http://127.0.0.1:58043/api/v1/", timeout=10) as client:
        with stack(client, args.database, models, tree, output, worker=False):
            originals = {
                str(run_id): request(client, f"forecast-runs/{run_id}")
                for run_id, _, _ in records
            }
        if {row["scope"] for row in originals.values()} != SCOPES:
            raise ValueError("Missing one native demo scope")
        dump_path = bundle / "postgres.dump"
        tar_path = bundle / "models.tar.gz"
        command(binaries / "pg_dump.exe", "-Fc", "-f", str(dump_path), args.database)
        with tarfile.open(tar_path, "w:gz") as archive:
            for path in sorted(models.iterdir()):
                archive.add(path, arcname=path.name, recursive=False)
        inventory["validate_models"](tar_path)
        snapshot = {"version": 1, "files": inventory["inventory"](bundle)}
        write(bundle / "manifest.json", snapshot)
        database = f"native_release_restore_{uuid4().hex[:10]}"
        command(binaries / "createdb.exe", database)
        command(
            binaries / "pg_restore.exe",
            "--single-transaction",
            "--exit-on-error",
            "--no-owner",
            "--no-privileges",
            "-d",
            database,
            str(dump_path),
        )
        with tarfile.open(tar_path, "r:gz") as archive:
            archive.extractall(copy, filter="data")
        with stack(client, database, copy, tree, output, worker=True):
            for original in originals.values():
                restored_result(client, original)

    runs = [
        {
            "scope": originals[str(run_id)]["scope"],
            "entity_id": originals[str(run_id)]["entity_id"],
            "experiment_version": "1",
            "training_id": str(training_id),
            "forecast_id": str(run_id),
            "model_sha256": originals[str(run_id)]["provenance"]["artifact_sha256"],
            "restore_points": 12,
        }
        for run_id, training_id, _ in records
    ]
    write(
        output / "native-demo-manifest.json",
        {
            "validation_environment": "native-windows-postgresql",
            "compose_verified": False,
            "dataset_id": source_datasets.pop(),
            "runs": runs,
            "snapshot": snapshot,
            "source_revision": args.revision,
            "lock_sha256": {
                name: sha256(tree / name)
                for name in ("backend/uv.lock", "frontend/package-lock.json")
            },
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("tree", "models", "pg-bin", "output"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    for name in ("revision", "database"):
        parser.add_argument(f"--{name}", required=True)
    run(parser.parse_args())


if __name__ == "__main__":
    main()
