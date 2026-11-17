"""Capture D00 provenance without copying sales rows or model payloads."""

import argparse
import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def fingerprint(path):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return {
        "path": path.relative_to(ROOT).as_posix(),
        "bytes": path.stat().st_size,
        "sha256": digest,
    }


def capture(output):
    paths = {
        ROOT / name
        for name in (
            "backend/uv.lock",
            "frontend/package-lock.json",
            "docs/contracts/experiment-v1.json",
            "backend/app/experiment-v1.json",
            "backend/app/f09-selection.json",
            "backend/app/f09-evaluation.json",
        )
    }
    for folder in (
        "data/raw",
        "data/canonical",
        "artifacts/evaluations",
        "artifacts/models",
        "docs/evidence",
    ):
        paths.update(
            p
            for p in (ROOT / folder).rglob("*")
            if p.is_file()
            and p.name != ".gitkeep"
            and "v2" not in p.relative_to(ROOT / folder).parts
            and not p.name.startswith("D00-")
        )
    files = [fingerprint(p) for p in sorted(paths) if p != output]
    status = git("status", "--porcelain=v1", "--untracked-files=all").decode("utf-8")
    diff = git("diff", "HEAD", "--binary")
    untracked = (
        git("ls-files", "--others", "--exclude-standard", "-z").decode().split("\0")
    )
    result = {
        "schema_version": 1,
        "captured_at_utc": datetime.now(UTC).isoformat(),
        "source_commit": git("rev-parse", "HEAD").decode().strip(),
        "branch": git("branch", "--show-current").decode().strip(),
        "working_tree_status": status,
        "tracked_diff_sha256": hashlib.sha256(diff).hexdigest(),
        "untracked_files": [
            fingerprint(ROOT / p)
            for p in sorted(untracked)
            if p and (ROOT / p).is_file() and ROOT / p != output
        ],
        "files": files,
        "scope": "Local files only; no live database/container state or accuracy rerun.",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation preserves previous snapshots.
    with output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(f"Captured {len(files)} file fingerprints: {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    capture(parser.parse_args().output.resolve())
