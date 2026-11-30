"""Record protected dataset and model files before and after final validation."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path


PINS = ("main", "research/phase-5", "feature/final-project-integration")
EXPLICIT = (
    "docs/reproducibility/datasets.json",
    "docs/delivery/rapor.pdf",
    "docs/delivery/poster.pdf",
    "docs/delivery/sunum.pptx",
    "artifacts/evaluations/goal-academic/RAD.txt",
    "artifacts/evaluations/goal-academic/SDD.txt",
    "artifacts/evaluations/goal-academic/SDD-uml.txt",
    "artifacts/evaluations/final-integration-worktree/final-delivery/FINAL-PROJECT-REPORT.pdf",
    "output/pdf/research-phase-5/AI-Based-Sales-Forecasting-Comprehensive-Research-Report-TR.pdf",
    "artifacts/evaluations/iowa-overfitting-audit/audit.py",
    "artifacts/evaluations/iowa-overfitting-audit/product_context.py",
    "artifacts/evaluations/iowa-overfitting-audit/results.json",
    "artifacts/evaluations/iowa-overfitting-audit/product-context.json",
    "artifacts/evaluations/iowa-overfitting-audit/RAPOR.md",
)
EXPERIMENTS = (
    "iowa-earlier-history", "iowa-long-history", "phase-five", "phase-five/holdouts/2025-jan-aug",
)


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def inventory(root):
    with_manifest = read_json(root / "docs/reproducibility/datasets.json")["files"]
    pinned = {entry["path"]: entry["sha256"] for entry in with_manifest if entry.get("sha256")}
    files = set(EXPLICIT) | {
        path for path in pinned if (root / path).is_file()
    } | {
        path.relative_to(root).as_posix()
        for exp in EXPERIMENTS
        for path in (root / "artifacts/evaluations" / exp).glob("*")
        if path.is_file() and (
            path.suffix in {".npz", ".zip"}
            or path.name.startswith(("seal", "opening", "test-"))
            or path.name in {"archive-audit.json", "development-scores.json", "development-summary.json"}
        )
    } | {
        path.relative_to(root).as_posix() for path in (root / "artifacts/models").rglob("*")
        if path.is_file() and path.name != ".gitkeep"
    }
    digests = {}
    for name in sorted(files):
        path = root / name
        if path.is_file():
            digests[name] = sha(path)
    return {
        "git_refs": {ref: git(root, "rev-parse", ref) for ref in PINS},
        "protected_files_sha256": digests,
        "manifest_digest_mismatches": [
            name for name, digest in digests.items() if name in pinned and pinned[name] != digest
        ],
        "explicit_missing_files": sorted(set(EXPLICIT) - digests.keys()),
        "available_manifest_pins": sum(path in digests for path in pinned),
        "manifest_pins_unavailable_here": sorted(pinned.keys() - digests.keys()),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--compare", type=Path)
    args = parser.parse_args()
    current = inventory(args.root)
    if args.compare:
        start = read_json(args.compare)
        current["comparison"] = {
            label: current[label] == start[label] for label in (
                "git_refs", "protected_files_sha256", "manifest_digest_mismatches",
                "explicit_missing_files", "manifest_pins_unavailable_here",
            )
        }
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(current, stream, indent=2)
        stream.write("\n")
    print(f"{len(current['protected_files_sha256'])} protected files hashed; "
          f"{len(current['manifest_digest_mismatches'])} differ from manifest; "
          f"{len(current['explicit_missing_files'])} explicit references unavailable.")
    if args.compare and not all(current["comparison"].values()):
        raise SystemExit("Protected-state comparison changed. See the independent snapshot.")


if __name__ == "__main__":
    main()
