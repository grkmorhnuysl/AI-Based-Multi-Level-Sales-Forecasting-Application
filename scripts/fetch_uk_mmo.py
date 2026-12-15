"""Restore missing UK MMO files from the pinned public release. Run from repo root."""

import json
import shutil
import tempfile
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen

from astra_mmo_data import ROOT, SOURCES, digest


def ensure_file(entry):
    name = entry["file"]
    url = urlsplit(entry["url"])
    if (
        Path(name).name != name
        or ":" in name
        or url.scheme != "https"
        or url.netloc != "assets.publishing.service.gov.uk"
    ):
        raise ValueError("Unexpected path or source")
    path = ROOT / name
    if not path.exists():
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            part = Path(tmp) / "download"
            with urlopen(entry["url"], timeout=120) as src, part.open("xb") as dest:
                shutil.copyfileobj(src, dest, 1024 * 1024)
            if digest(part) != entry["sha256"]:
                raise ValueError(f"Download mismatch for {name}")
            path.hardlink_to(part)
    if digest(path) != entry["sha256"]:
        raise ValueError(f"Existing file differs, left unchanged: {name}")
    print("Verified", name)


if __name__ == "__main__":
    ROOT.mkdir(exist_ok=True, parents=True)
    for item in json.loads(SOURCES.read_text(encoding="utf-8"))["files"]:
        ensure_file(item)
