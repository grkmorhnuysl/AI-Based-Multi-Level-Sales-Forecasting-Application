from pathlib import Path

import pytest

from app.canonical_csv import MAX_REPORTED_ISSUES, validate_canonical_csv

FIXTURES = Path(__file__).resolve().parents[2] / "data" / "fixtures"


@pytest.mark.parametrize(
    "invoice,quantity,price,revenue",
    [
        ("C1", "1", "2", "2"),
        ("c1", "1", "2", "2"),
        ("I1", "-1", "2", "-2"),
        ("I1", "1", "0", "0"),
        ("I1", "1", "-2", "-2"),
        ("I1", "1", "2", "1.99"),
    ],
)
def test_positive_sales_policy_rejects_net_or_inconsistent_rows(invoice, quantity, price, revenue):
    header = (FIXTURES / "valid_small.csv").read_bytes().splitlines()[0]
    row = f"2020-01-01,{invoice},p,,,{quantity},{price},{revenue},sheet,2,item".encode()
    assert not validate_canonical_csv(header + b"\n" + row).accepted


def test_canonical_fixtures():
    valid = validate_canonical_csv((FIXTURES / "valid_small.csv").read_bytes())
    assert valid.accepted
    assert valid.valid_count == valid.total_count

    invalid = validate_canonical_csv((FIXTURES / "invalid_date.csv").read_bytes())
    assert not invalid.accepted
    assert [(issue.row, issue.field) for issue in invalid.issues] == [(3, "sale_date")]


def test_rows_after_issue_limit_are_still_invalid():
    header, valid, *_ = (FIXTURES / "valid_small.csv").read_bytes().splitlines()
    bad = [f"2011-01-01broken,I1,0001,,,1,1,1,Test,{n},synthetic".encode() for n in range(1, 301)]
    result = validate_canonical_csv(b"\n".join([header, *bad, valid]))
    assert not result.accepted
    assert result.total_count == 301
    assert result.valid_count == 1
    assert result.issue_count == 300
    assert len(result.issues) == MAX_REPORTED_ISSUES
