"""Build a development-only panel, without parsing holdout amounts."""

import csv
import json
from decimal import Decimal
from collections import Counter
from pathlib import Path
from astra_iowa_data import digest

SOURCES = Path("docs/contracts/uk-mmo-sources.json")
ROOT = Path("data/raw/uk-mmo")
OUT = ROOT / "development"
PANEL = OUT / "monthly_2012_2023.csv"


def read_part(path, start, stop, totals, stats):
    months = set()
    end = False
    with path.open(encoding="utf-8-sig", newline="") as f:
        columns = next(csv.reader(f))
        if (
            columns[:2] != ["Year", "Month"]
            or columns[-1] != "Value (£) (a)"
            or columns[8] != "Species Code"
            or columns[11] != "Landed Weight (tonnes)"
        ):
            raise ValueError("Schema mismatch")
        for line in f:
            if line.startswith("END OF DATA,"):
                end = True
                break
            year, month, _ = line.split(",", 2)
            y, m = int(year), int(month)
            if not start <= y <= stop or not 1 <= m <= 12:
                raise ValueError("Date out of range")
            months.add((y, m))
            if y >= 2024:
                continue
            row = next(csv.reader([line], strict=True))
            if len(row) != len(columns) or not row[8].strip():
                raise ValueError(f"Missing code or columns {y}-{m}")
            value, weight = Decimal(row[12]), Decimal(row[11])
            if not value.is_finite() or not weight.is_finite():
                raise ValueError("Missing value")
            code = row[8].strip()
            key = (f"{y}-{m:02d}", code)
            if key not in totals:
                totals[key] = [Decimal(0), Decimal(0), 0]
            a = totals[key]
            a[0] += value
            a[1] += weight
            a[2] += 1
            stats["rows"] += 1
            stats["negative"] += int(value < 0)
            stats["zero"] += int(value == 0)
    if not end or months != {
        (y, m) for y in range(start, stop + 1) for m in range(1, 13)
    }:
        raise ValueError("Incomplete file or missing month")
    return len(months)


def run():
    meta = json.loads(SOURCES.read_text(encoding="utf-8-sig"))
    files = meta["files"]
    for item in files:
        if digest(ROOT / item["file"]) != item["sha256"]:
            raise ValueError(item["file"])
    totals = {}
    stats = Counter()
    months = 0
    for item, (lo, hi) in zip(
        files[:3], [(2012, 2015), (2016, 2019), (2020, 2025)], strict=True
    ):
        months += read_part(ROOT / item["file"], lo, hi, totals, stats)
    OUT.mkdir(exist_ok=True)
    tmp = PANEL.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            ["month", "species_code", "revenue_gbp", "landed_tonnes", "source_rows"]
        )
        for k in sorted(totals):
            w.writerow([*k, *totals[k]])
    tmp.replace(PANEL)
    record = dict(
        source=digest(SOURCES),
        code=digest(Path(__file__)),
        output=digest(PANEL),
        months=months,
        development=dict(stats),
        observed_cells=len(totals),
        codes=len({k[1] for k in totals}),
        missing_months=[],
        closed=["2024", "2025"],
    )
    (OUT / "audit.json").write_text(json.dumps(record, indent=2))
    print(record)


if __name__ == "__main__":
    run()
