"""Validate both invoice numbering formats in the 2013–2017 development exports."""

import argparse
from pathlib import Path

from iowa_history_source import invoice_profile, normalized, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    report = {}
    for year in range(2013, 2018):
        gross, _, _ = normalized(args.directory / f"iowa-{year}.zip", year)
        key = gross.invoice_id
        legacy = key.str.fullmatch(r"S[0-9]{11,}")
        modern = key.str.fullmatch(r"INV-[0-9]{11,}")
        # Add a scheme digit before the invoice portion, preserving the five-digit line suffix.
        gross.loc[legacy, "invoice_id"] = "INV-1" + key[legacy].str.slice(1)
        gross.loc[modern, "invoice_id"] = "INV-0" + key[modern].str.slice(4)
        report[year] = {
            "legacy_invoice_lines": int(legacy.sum()),
            "modern_invoice_lines": int(modern.sum()),
            **invoice_profile(gross),
        }
        print(
            f"{year}: {report[year]['validated_invoice_groups']:,} validated invoices",
            flush=True,
        )
    write_json(args.directory / "development-invoice-formats.json", report)


if __name__ == "__main__":
    main()
