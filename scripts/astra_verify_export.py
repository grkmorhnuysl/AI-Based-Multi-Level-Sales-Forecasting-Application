"""Produce a separate verified 2020 ledger only for identical duplicate records."""

import hashlib
import json
from zipfile import ZIP_DEFLATED, ZipFile

from astra_iowa_data import RAW, digest


def verify():
    source = RAW / "2020.zip"
    folder = RAW / "verified"
    folder.mkdir(exist_ok=True)
    temp = folder / "dedup.tmp"
    seen = {}
    repeated = 0
    header = None
    with (
        ZipFile(source) as z,
        ZipFile(temp, "w", compression=ZIP_DEFLATED, compresslevel=1) as out,
    ):
        with out.open("2020.csv", "w") as dst:
            for part in z.infolist():
                with z.open(part) as f:
                    columns = f.readline()
                    if header is None:
                        header = columns
                        dst.write(header)
                    if header != columns or header.split(b",")[0] != b"invoice_id":
                        raise ValueError("Changed header")
                    for line in f:
                        key = line.split(b",", 1)[0]
                        if not key.startswith(b"INV-"):
                            raise ValueError(
                                "Unexpected invoice key or multiline record"
                            )
                        value = hashlib.sha256(line.rstrip(b"\r\n")).digest()
                        if key in seen:
                            if value != seen[key]:
                                raise ValueError("Non-identical invoice")
                            repeated += 1
                        else:
                            dst.write(line)
                            seen[key] = value
    if len(seen) != 2614365 or repeated != 416410:
        raise ValueError("Count mismatch")
    target = folder / "2020.zip"
    temp.replace(target)
    audit = {
        "raw": digest(source),
        "derived": digest(target),
        "unique": len(seen),
        "repeated": repeated,
    }
    (folder / "audit.json").write_text(json.dumps(audit, indent=2))
    print(audit)


if __name__ == "__main__":
    verify()
