"""Optional UCI 502 import. Run with uv run --project backend --locked --extra data python."""

import hashlib
import json
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from app.retail_workbook import prepare

URL = "https://archive.ics.uci.edu/static/public/502/online%2Bretail%2Bii.zip"
ARCHIVE = "572e36277c2390fbfde10664750731e0a86f55e33470d91919085f0408e67bfb"
BOOK = "bcbe73b35f5b7babf197fb0cb983a11f5d9ff929078d4aa53d171b1f2df2e980"
CSV = "417bf65ca7dd5db6b53e7360de3ac6890a9c1aa8dddeb13e731fa698296c6deb"


def verify(path, expected):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"SHA-256 uyuşmuyor. Dosyayı inceleyin: {path.name}")


def main(root):
    raw, out = root / "raw", root / "canonical"
    raw.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    archive = raw / "uci-502.zip"
    csv = out / "online_retail_II.csv"
    profile = out / "online_retail_II.profile.json"
    if csv.exists() or profile.exists():
        verify(csv, CSV)
        saved = json.loads(profile.read_bytes())
        if saved["canonical_sha256"] != CSV or saved["raw_sha256"] != BOOK:
            raise ValueError("Profil uyuşmuyor. Mevcut dosyalar korundu.")
        print("Doğrulanmış CSV zaten hazır.")
        return
    with tempfile.TemporaryDirectory(dir=root) as directory:
        stage = Path(directory)
        if not archive.exists():
            print("UCI Online Retail II indiriliyor (~46 MB).", flush=True)
            with (
                urllib.request.urlopen(URL, timeout=120) as src,
                (stage / archive.name).open("wb") as dest,
            ):
                shutil.copyfileobj(src, dest)
            verify(stage / archive.name, ARCHIVE)
            (stage / archive.name).replace(archive)
        verify(archive, ARCHIVE)
        with zipfile.ZipFile(archive) as z:
            book = Path(z.extract("online_retail_II.xlsx", stage))
        verify(book, BOOK)
        print(
            "Bir milyondan fazla satır dönüştürülüyor. Birkaç dakika sürebilir.",
            flush=True,
        )
        report = prepare(book, stage / csv.name, verify_uci_coverage=True)
        verify(stage / csv.name, CSV)
        (stage / profile.name).write_text(
            json.dumps(report, ensure_ascii=False), encoding="utf8"
        )
        (stage / csv.name).replace(csv)
        (stage / profile.name).replace(profile)
    print("Online Retail II hazır.", CSV)


if __name__ == "__main__":
    main(Path(__file__).resolve().parents[1] / "data")
