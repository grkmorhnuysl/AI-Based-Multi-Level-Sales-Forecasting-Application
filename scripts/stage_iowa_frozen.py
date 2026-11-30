"""Stage the original frozen Iowa inputs from a private bundle in a clean checkout."""

import argparse
import json
import shutil
from pathlib import Path

from research_data import ROOT, get_path, publish_verified, verify

MANIFEST = ROOT / "docs/reproducibility/frozen-iowa-2025.json"
REPLAY_OUTPUT = ROOT / "artifacts/evaluations/phase-five/holdouts/2025-jan-aug"


def stage(bundle):
    if bundle == ROOT or REPLAY_OUTPUT.exists():
        raise ValueError("Use a separate checkout with no existing Jan-Aug replay output")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for name, sha in manifest["checkout"].items():
        verify(get_path(ROOT, name), {"sha256": sha, "bytes": None})
    pending = []
    for name, sha in manifest["private_bundle"].items():
        target = get_path(ROOT, name)
        source = get_path(bundle, name)
        entry = {"sha256": sha, "bytes": None}
        if target.exists():
            verify(target, entry)
            continue
        verify(source, entry)
        pending.append((source, target, entry))
    for source, target, entry in pending:
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_name(f"{target.name}.stage.part")
        if not partial.exists():
            with source.open("rb") as original, partial.open("xb") as copy:
                shutil.copyfileobj(original, copy)
        verify(partial, entry)
        publish_verified(partial, target)
    print(
        f"Verified {len(manifest['checkout'])} checkout and "
        f"{len(manifest['private_bundle'])} private input paths"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path, help="private bundle root preserving repository paths")
    args = parser.parse_args()
    try:
        stage(args.bundle.resolve(strict=True))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Stage failed: {error}\n")


if __name__ == "__main__":
    main()
