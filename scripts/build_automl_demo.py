"""Generate the small, synthetic monthly panel used by the AutoML tutorial."""

import hashlib
import json
import random
from pathlib import Path


def build(destination: Path):
    rng = random.Random(42)
    months = [f"{2016 + i // 12}-{i % 12 + 1:02d}" for i in range(96)]
    rows = [
        (
            "sale_date,invoice_no,product_id,customer_id,country,quantity,unit_price,"
            "revenue,source_sheet,source_row,description"
        )
    ]
    for i, month in enumerate(months):
        seasonal = (0, -3, 1, 2, 4, 0, -4, -2, 1, 3, 6, 8)[i % 12]
        for code, qty, price, buyer, country in [
            ("A", 72 + 2 * i + seasonal + rng.randint(-4, 4), 10, "D1", "UK"),
            ("B", 30 + 2 * seasonal + rng.randint(-3, 3), 6 + i // 36, "D2", "Ireland"),
            ("C", rng.randint(2, 8) if i % 3 == 0 else 0, 12, "D3", "UK"),
        ]:
            if qty:
                line = len(rows) + 1
                rows.append(
                    f"{month}-01,S{line},{code},{buyer},{country},{qty},{price},"
                    f"{qty * price},AutoML,{line},Synthetic"
                )
    raw = ("\n".join(rows) + "\n").encode()
    metadata = {
        "schema_version": "1",
        "policy_version": "positive-sales-gbp-v1",
        "currency": "GBP",
        "date_convention": "source-local-calendar-date",
        "canonical_sha256": hashlib.sha256(raw).hexdigest(),
        "source": {"kind": "synthetic", "series_source_id": "automl-demo-v1"},
        "coverage": {
            "complete_months": months,
            "partial_months": [],
            "unknown_months": [],
        },
    }
    (destination / "automl_demo.csv").write_bytes(raw)
    (destination / "automl_demo.metadata.json").write_bytes(
        (json.dumps(metadata, indent=2) + "\n").encode()
    )


if __name__ == "__main__":
    build(Path(__file__).resolve().parents[1] / "data" / "fixtures")
