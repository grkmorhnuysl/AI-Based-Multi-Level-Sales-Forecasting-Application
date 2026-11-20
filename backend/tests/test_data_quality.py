import csv
import hashlib

import pytest

from app.canonical_csv import COLUMNS
from app.data_quality import audit


def fixture(tmp_path):
    path = tmp_path / "sales.csv"
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(COLUMNS)
        for source_row in (2, 3):
            writer.writerow(
                ("2020-01-02", "1", "p", "", "UK", "2", "3", "6", "sheet", source_row, "item")
            )
    profile = {
        "canonical_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "canonical_rows": 2,
        "raw_rows": 3,
        "exclusions": {"cancelled_invoice": 1},
        "policy_version": "positive-sales-gbp-v1",
        "coverage": {
            "complete_months": ["2020-01", "2020-02"],
            "partial_months": ["2020-04"],
            "unknown_months": [],
        },
    }
    return path, profile


def test_quality_preserves_duplicates_and_distinguishes_missing_months(tmp_path):
    path, profile = fixture(tmp_path)
    before = path.read_bytes()
    result = audit(path, profile)
    assert path.read_bytes() == before
    assert result == audit(path, profile)
    assert result["duplicate_content_suspicions"] == 1
    assert result["rows"] == 2
    assert result["revenue_gbp"] == "12.0000"
    assert result["unknown_identifiers"]["customer_id"]["revenue_share"] == 1
    assert result["months"]["2020-02"]["zero_sales"] is True
    assert result["months"]["2020-03"] == {"rows": 0, "status": "unknown", "zero_sales": None}
    assert result["months"]["2020-04"]["zero_sales"] is None
    assert result["issues"] == {}


@pytest.mark.parametrize("change", ["hash", "count", "exclusion", "coverage", "policy"])
def test_quality_rejects_untrusted_profile(tmp_path, change):
    path, profile = fixture(tmp_path)
    if change == "hash":
        profile["canonical_sha256"] = "wrong"
    elif change == "count":
        profile["canonical_rows"] = 3
    elif change == "exclusion":
        profile["raw_rows"] = 4
    elif change == "policy":
        profile["policy_version"] = "net-revenue-v1"
    else:
        profile["coverage"]["unknown_months"] = ["2020-01"]
    with pytest.raises(ValueError):
        audit(path, profile)
