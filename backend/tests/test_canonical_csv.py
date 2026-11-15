from pathlib import Path

from app.canonical_csv import MAX_REPORTED_ISSUES, validate_canonical_csv

FIXTURES = Path(__file__).resolve().parents[2] / "data" / "fixtures"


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
