"""Back up and restore a stopped Compose application's PostgreSQL and model volumes."""

import argparse
import hashlib
import json
import re
import subprocess
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory

DATABASE = "postgres.dump"
MODELS = "models.tar.gz"
MANIFEST = "manifest.json"
MODEL_ROOT = "/app/artifacts/models"
MODEL_NAME = re.compile(r"[0-9a-f-]{36}(?:\.validation)?\.json")


def compose(project, *args, **kwargs):
    return subprocess.run(["docker", "compose", "-p", project, *args], check=True, **kwargs)


def require_stopped(project):
    running = compose(
        project,
        "ps",
        "--status",
        "running",
        "--services",
        "api",
        "worker",
        capture_output=True,
        text=True,
    ).stdout
    if running.strip():
        raise ValueError("Stop api and worker before using a snapshot.")


def database(project, command, **kwargs):
    return compose(project, "exec", "-T", "db", "sh", "-ec", command, **kwargs)


def model_volume(project, *args, **kwargs):
    return compose(project, "run", "--rm", "--no-deps", "-T", "worker", *args, **kwargs)


def inventory(directory):
    result = {}
    for name in (DATABASE, MODELS):
        path = directory / name
        with path.open("rb") as source:
            result[name] = {
                "sha256": hashlib.file_digest(source, "sha256").hexdigest(),
                "bytes": path.stat().st_size,
            }
    return result


def validate_models(path):
    names = set()
    with tarfile.open(path, "r:gz") as archive:
        for member in archive:
            name = member.name.removeprefix("./")
            if member.isdir() and name == ".":
                continue
            if not member.isfile() or not MODEL_NAME.fullmatch(name) or name in names:
                raise ValueError("Unexpected entry in model archive.")
            names.add(name)


def backup(project, bundle):
    require_stopped(project)
    if bundle.exists():
        raise ValueError("Snapshot directory already exists.")
    with TemporaryDirectory(dir=bundle.parent) as scratch:
        staged = Path(scratch) / "bundle"
        staged.mkdir()
        with (staged / DATABASE).open("wb") as target:
            database(project, 'pg_dump -Fc -U "$POSTGRES_USER" -d "$POSTGRES_DB"', stdout=target)
        with (staged / MODELS).open("wb") as target:
            model_volume(project, "tar", "-czf", "-", "-C", MODEL_ROOT, ".", stdout=target)
        validate_models(staged / MODELS)
        (staged / MANIFEST).write_text(
            json.dumps({"version": 1, "files": inventory(staged)}, indent=2) + "\n",
            encoding="utf-8",
        )
        if bundle.exists():
            raise ValueError("Snapshot directory already exists.")
        staged.rename(bundle)


def restore(project, bundle):
    manifest = json.loads((bundle / MANIFEST).read_bytes())
    if manifest != {"version": 1, "files": inventory(bundle)}:
        raise ValueError("Snapshot manifest does not match the files.")
    validate_models(bundle / MODELS)
    require_stopped(project)
    relations = database(
        project,
        'psql -XAt -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c '
        "\"SELECT count(*) FROM pg_tables WHERE schemaname = 'public'\"",
        capture_output=True,
        text=True,
    )
    if relations.stdout.strip() != "0":
        raise ValueError("Restore requires an empty PostgreSQL database.")
    files = model_volume(project, "ls", "-A", MODEL_ROOT, capture_output=True, text=True)
    if files.stdout.strip():
        raise ValueError("Restore requires an empty model volume.")
    with (bundle / MODELS).open("rb") as source:
        model_volume(project, "tar", "-xzf", "-", "-C", MODEL_ROOT, stdin=source)
    with (bundle / DATABASE).open("rb") as source:
        database(
            project,
            "pg_restore --single-transaction --exit-on-error --no-owner --no-privileges "
            '-U "$POSTGRES_USER" -d "$POSTGRES_DB"',
            stdin=source,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("backup", "restore"))
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--project", required=True, help="Compose project name")
    args = parser.parse_args()
    operation = backup if args.operation == "backup" else restore
    try:
        operation(args.project, args.bundle.resolve())
    except (OSError, ValueError, subprocess.CalledProcessError, tarfile.TarError) as error:
        parser.exit(1, f"{args.operation} failed: {error}\n")
    print(f"{args.operation} complete")


if __name__ == "__main__":
    main()
