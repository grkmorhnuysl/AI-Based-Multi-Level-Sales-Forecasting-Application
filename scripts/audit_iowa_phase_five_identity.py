"""Describe invoice ID conflicts before the reserved Iowa opening."""

import argparse
from pathlib import Path

from iowa_history_experiment import read_json
from iowa_history_source import COLUMNS, digest, read_archive, write_json
from iowa_phase_five import CONTRACT
from iowa_phase_five_holdout import verify_forecast_lock


def audit(path):
    start_hash = digest(path)
    raw = read_archive(path)
    for column in COLUMNS:
        raw[column] = raw[column].str.strip()
    ids = raw.invoice_id
    repeated = raw.loc[ids.duplicated(keep=False)]
    diversity = repeated.groupby("invoice_id").nunique(dropna=False)
    conflicts = diversity.gt(1)
    conflicting_ids = conflicts.index[conflicts.any(axis=1)]
    if digest(path) != start_hash:
        raise ValueError("Archive changed during its identity audit")
    return {"classification": "archive_identity_audit_only", "source_archive_sha256": start_hash,
            "raw_rows": len(raw), "distinct_invoice_ids": int(ids.nunique()),
            "missing_invoice_ids": int(ids.eq("").sum()), "extra_rows_with_repeated_id": int(ids.duplicated().sum()),
            "identical_projected_records_dropped": int(repeated.duplicated().sum()),
            "conflicting_invoice_id_count": len(conflicting_ids),
            "conflict_id_count_by_predeclared_field": {key: int(value) for key, value in conflicts.sum().items()},
            "conflicting_invoice_id_length_counts": {str(length): int(count) for length, count in
                                                     conflicting_ids.str.len().value_counts().sort_index().items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("research_directory", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--require-clean", action="store_true", help="Reject row count or ID conflicts before opening")
    args = parser.parse_args()
    verify_forecast_lock(args.research_directory.resolve(), "2025")
    report = audit(args.archive)
    write_json(args.evidence, report)
    if args.require_clean:
        expected_rows = read_json(CONTRACT)["holdouts"]["2025"]["expected_raw_rows"]
        require_clean(report, expected_rows)


def require_clean(report, expected_rows):
    if report["raw_rows"] != expected_rows:
        raise ValueError(f"Expected {expected_rows:,} raw rows, found {report['raw_rows']:,}")
    if report["missing_invoice_ids"] or report["conflicting_invoice_id_count"]:
        raise ValueError("Missing or conflicting invoice IDs would prevent the sealed normalization")


if __name__ == "__main__":
    main()
