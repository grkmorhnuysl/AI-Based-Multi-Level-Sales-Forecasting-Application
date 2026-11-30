"""Check candidate Git additions for local data and recognizable credentials."""

import argparse
import re
import subprocess
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 10 * 1024 * 1024
LOCAL_PREFIXES = (
    "data/raw/",
    "data/canonical/",
    "data/research/",
    "artifacts/evaluations/",
    "artifacts/models/",
)
LOCAL_EXTENSIONS = {
    ".csv",
    ".tsv",
    ".parquet",
    ".xlsx",
    ".xls",
    ".zip",
    ".gz",
    ".7z",
    ".dmp",
    ".dump",
    ".npz",
    ".npy",
    ".joblib",
    ".pickle",
    ".pkl",
    ".part",
    ".partial",
    ".crdownload",
    ".pem",
    ".pfx",
    ".key",
    ".bak",
    ".sqlite",
    ".db",
    ".dta",
}
SECRET = re.compile(
    rb"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----"
    rb"|(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]{24,}"
    rb"|AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9_-]{32,}"
)
USER_PATH = re.compile(rb"(?i)(?:[a-z]:[/\\]+(?:users|projects)[/\\]+[^\s\"`]+|/Users/[^\s\"`]+/)")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def candidate_paths(base, staged):
    args = ["diff", "--name-only", "--diff-filter=ACMR", "-z"]
    if staged:
        args.append("--cached")
    raw = git(*args, base, "--")
    if not staged:
        raw += git("ls-files", "--others", "--exclude-standard", "-z")
    return sorted({name.decode("utf-8") for name in raw.split(b"\0") if name})


def check(path, staged):
    name = PurePosixPath(path).name.lower()
    if path.lower().startswith(LOCAL_PREFIXES) and name != ".gitkeep":
        return "private data directory"
    if name == ".env" or (name.startswith(".env.") and name != ".env.example"):
        return "local environment file"
    if PurePosixPath(path).suffix.lower() in LOCAL_EXTENSIONS and not path.startswith(
        "data/fixtures/"
    ):
        return "raw data, model, backup or credential extension"
    if staged:
        size = int(git("cat-file", "-s", f":{path}"))
    else:
        source = ROOT / path
        if source.is_symlink():
            return "symbolic link requires review"
        size = source.stat().st_size
    if size > MAX_BYTES:
        return f"file exceeds {MAX_BYTES // 1024**2} MiB"
    body = git("show", f":{path}") if staged else source.read_bytes()
    if SECRET.search(body):
        return "possible credential"
    if USER_PATH.search(body):
        return "absolute machine-specific path"
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--against", default="origin/main", help="local comparison ref")
    parser.add_argument(
        "--staged", action="store_true", help="check the Git index including commits"
    )
    args = parser.parse_args()
    if args.against.startswith("-"):
        parser.error("Expected a Git ref")
    items = candidate_paths(args.against, args.staged)
    findings = [(path, finding) for path in items if (finding := check(path, args.staged))]
    for path, finding in findings:
        print(f"REVIEW {path}: {finding}")
    print(f"Checked {len(items)} paths; {len(findings)} findings")
    return int(bool(findings))


if __name__ == "__main__":
    raise SystemExit(main())
