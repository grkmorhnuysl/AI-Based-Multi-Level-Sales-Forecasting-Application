"""List, fetch, or verify pinned research inputs without changing the application."""

import argparse
import json
import os
import shutil
import subprocess
import sys
from hashlib import file_digest
from pathlib import Path
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "docs/reproducibility/datasets.json"


def get_path(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"Dataset path escapes the checkout: {name}")
    return path


def verify(path, entry, deep=False):
    if not entry["sha256"]:
        raise ValueError("No historical checksum is recorded for this input")
    size = entry["bytes"]
    if size is not None and path.stat().st_size != size:
        raise ValueError(f"Size differs from the pinned copy ({size} bytes)")
    with path.open("rb") as stream:
        actual = file_digest(stream, "sha256").hexdigest()
    if actual != entry["sha256"]:
        raise ValueError(f"SHA-256 differs: {actual}")
    if deep and entry.get("format") == "zip" and entry["access"] != "incomplete":
        with ZipFile(path) as archive:
            bad = archive.testzip()
            if bad is not None:
                raise ValueError(f"ZIP member failed CRC: {bad}")
    return actual


def publish_verified(partial, destination):
    if os.name == "nt":
        partial.rename(destination)
    else:
        destination.hardlink_to(partial)
        partial.unlink()


def download(path, entry):
    if entry["access"] != "auto":
        raise ValueError("Use the inventory's manual procedure for this input")
    if path.exists():
        return verify(path, entry)
    curl = shutil.which("curl") or shutil.which("curl.exe")
    if not curl:
        raise ValueError("Install curl or use the manual download procedure")
    if not entry.get("download_url", "").startswith("https://"):
        raise ValueError("Expected an official HTTPS download URL")
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".part")
    if not partial.exists() or partial.stat().st_size != entry["bytes"]:
        try:
            subprocess.run(
                [
                    curl,
                    "--fail",
                    "--show-error",
                    "--location",
                    "--proto",
                    "=https",
                    "--proto-redir",
                    "=https",
                    "--connect-timeout",
                    "20",
                    "--max-time",
                    "900",
                    "--continue-at",
                    "-",
                    "--output",
                    str(partial),
                    entry["download_url"],
                ],
                check=True,
            )
        except subprocess.CalledProcessError as error:
            raise ValueError(
                f"Transfer failed (curl {error.returncode}); partial kept at {partial.name}"
            ) from error
    sha = verify(partial, entry)
    publish_verified(partial, path)
    return sha


def extract_online_retail(root, entries):
    source = entries["online-retail-ii-zip"]
    workbook = entries["online-retail-ii-workbook"]
    archive_path = get_path(root, source["path"])
    destination = get_path(root, workbook["path"])
    verify(archive_path, source)
    if destination.exists():
        return verify(destination, workbook)
    partial = destination.with_name(destination.name + ".extract.part")
    if not partial.exists():
        with ZipFile(archive_path) as archive:
            members = [
                member
                for member in archive.infolist()
                if Path(member.filename).name == "online_retail_II.xlsx"
            ]
            if len(members) != 1 or members[0].file_size != workbook["bytes"]:
                raise ValueError("Unexpected Online Retail II workbook member")
            with archive.open(members[0]) as source_file, partial.open("xb") as output:
                shutil.copyfileobj(source_file, output)
    sha = verify(partial, workbook)
    publish_verified(partial, destination)
    return sha


def write_online_retail_metadata(root, entries):
    canonical = entries["online-retail-ii-v1"]
    workbook = entries["online-retail-ii-workbook"]
    csv_path = get_path(root, canonical["path"])
    raw_sha = verify(get_path(root, workbook["path"]), workbook)
    canonical_sha = verify(csv_path, canonical)
    profile_path = csv_path.with_suffix(".profile.json")
    profile = json.loads(profile_path.read_text(encoding="utf-8-sig"))
    if profile["canonical_sha256"] != canonical_sha:
        raise ValueError("Workbook profile does not match the canonical CSV")
    metadata = {
        "schema_version": "1",
        "policy_version": "positive-sales-gbp-v1",
        "currency": "GBP",
        "date_convention": "source-local-calendar-date",
        "canonical_sha256": canonical_sha,
        "source": {
            "kind": "uci",
            "url": workbook["source_url"],
            "citation": "Chen, D. (2012). Online Retail II. UCI. doi:10.24432/C5CG6D",
            "license": "CC BY 4.0",
            "raw_sha256": raw_sha,
        },
        "coverage": profile["coverage"],
    }
    destination = csv_path.with_suffix(".metadata.json")
    with destination.open("x", encoding="utf-8") as output:
        json.dump(metadata, output, indent=2)
        output.write("\n")
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=("list", "download", "verify", "extract-retail", "retail-metadata")
    )
    parser.add_argument("ids", nargs="*")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument(
        "--deep", action="store_true", help="also verify CRCs of known complete ZIPs"
    )
    args = parser.parse_args()
    entries = {
        entry["id"]: entry for entry in json.loads(MANIFEST.read_text(encoding="utf-8"))["files"]
    }
    if args.action in ("download", "verify") and not args.ids:
        parser.error("Specify one or more inventory IDs; use list to see them")
    if unknown := set(args.ids) - entries.keys():
        parser.error("Unknown inventory IDs: " + ", ".join(sorted(unknown)))
    root = args.root.resolve()
    if args.action in ("extract-retail", "retail-metadata"):
        try:
            action = (
                extract_online_retail
                if args.action == "extract-retail"
                else write_online_retail_metadata
            )
            print(action(root, entries))
            return 0
        except (BadZipFile, KeyError, OSError, ValueError) as error:
            print(error, file=sys.stderr)
            return 1
    failed = False
    for key in args.ids or entries:
        entry = entries[key]
        if args.action == "list":
            print(f"{key:30} {entry['access']:12} {entry['path']}")
            continue
        try:
            path = get_path(root, entry["path"])
            sha = (
                download(path, entry)
                if args.action == "download"
                else verify(path, entry, args.deep)
            )
            print(f"OK {key} {sha}")
        except (BadZipFile, OSError, ValueError, RuntimeError) as error:
            print(f"FAIL {key}: {error}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
