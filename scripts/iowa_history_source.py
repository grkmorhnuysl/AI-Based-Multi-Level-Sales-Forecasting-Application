"""Build research-only Iowa monthly panels from official annual exports."""

import argparse
import json
from hashlib import file_digest
from pathlib import Path
from time import perf_counter
from zipfile import ZipFile

import numpy as np
import pandas as pd

DIMENSIONS = {
    "region": "county_fips_code",
    "product": "item_no",
    "customer": "store_no",
}
COLUMNS = (
    "invoice_id",
    "ordered_on",
    *DIMENSIONS.values(),
    "state_bottle_retail",
    "sales_bottles",
    "sales_dollars",
)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def write_json(path, result):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")


def read_archive(path):
    with ZipFile(path) as archive:
        files = sorted(name for name in archive.namelist() if name.endswith(".csv"))
        if not files:
            raise ValueError(f"No CSV in {path.name}")
        frames = []
        for filename in files:
            with archive.open(filename) as stream:
                frames.append(
                    pd.read_csv(
                        stream,
                        usecols=COLUMNS,
                        dtype=str,
                        na_filter=False,
                        encoding="utf-8-sig",
                    )
                )
    return pd.concat(frames, ignore_index=True)


def normalized(archive, year):
    rows = read_archive(archive)
    for col in COLUMNS:
        rows[col] = rows[col].str.strip()
    dates = pd.to_datetime(rows.ordered_on, format="%Y-%m-%d", errors="raise")
    if not dates.dt.year.eq(year).all():
        raise ValueError(f"Rows outside declared year {year}")
    if rows.invoice_id.eq("").any():
        raise ValueError(f"Missing invoice-line ID in {year}")
    repeats = rows.invoice_id.duplicated(keep=False)
    duplicate_lines = int(rows.invoice_id.duplicated().sum())
    if duplicate_lines:
        distinct = rows.loc[repeats].drop_duplicates()
        if distinct.invoice_id.duplicated().any():
            raise ValueError(f"Conflicting duplicate invoice-line IDs in {year}")
        rows = rows.loc[~rows.invoice_id.duplicated()].copy()

    dollar = pd.to_numeric(rows.sales_dollars, errors="coerce")
    bottles = pd.to_numeric(rows.sales_bottles, errors="coerce")
    valid = np.isfinite(dollar) & np.isfinite(bottles)
    if (dollar[valid] * 100 - (dollar[valid] * 100).round()).abs().gt(0.001).any():
        raise ValueError(f"Sub-cent sales detected in {year}")
    if (bottles[valid] % 1 != 0).any():
        raise ValueError(f"Noninteger bottle counts in {year}")
    positive = valid & dollar.gt(0) & bottles.gt(0)
    region = rows.county_fips_code.str.fullmatch(r"19[0-9]{3}")
    unit = pd.to_numeric(rows.state_bottle_retail, errors="coerce")
    check_price = positive & np.isfinite(unit) & unit.gt(0)
    quality = {
        "export_rows": len(rows) + duplicate_lines,
        "identical_duplicate_invoice_lines": duplicate_lines,
        "missing_numeric_rows": int((~valid).sum()),
        "nonpositive_quantity_or_amount": int((valid & ~positive).sum()),
        "negative_amount_rows": int(dollar.lt(0).sum()),
        "negative_amount_usd": round(float(dollar[dollar.lt(0)].sum()), 2),
        "gross_positive_lines": int(positive.sum()),
        "gross_positive_sales_usd": round(float(dollar[positive].sum()), 2),
        "inferred_positive_price_lines": int((positive & ~check_price).sum()),
        "stated_positive_price_lines": int(check_price.sum()),
        "price_times_quantity_diff_gt_cent_lines": int(
            ((bottles * unit - dollar).abs().gt(0.01001) & check_price).sum()
        ),
    }
    rows.loc[~region, "county_fips_code"] = ""
    for scope, col in DIMENSIONS.items():
        missing = positive & rows[col].eq("")
        quality[f"unassigned_{scope}_lines"] = int(missing.sum())
        quality[f"unassigned_{scope}_usd"] = round(float(dollar[missing].sum()), 2)

    identity_hashes = pd.util.hash_pandas_object(
        rows.invoice_id, index=False
    ).to_numpy()
    gross = rows.loc[
        positive, ["invoice_id", "ordered_on", *DIMENSIONS.values()]
    ].copy()
    gross["month"] = gross.ordered_on.str.slice(0, 7)
    gross["cents"] = (dollar[positive] * 100).round().astype("int64")
    gross["quantity"] = bottles[positive].astype("int64")
    gross["lines"] = 1
    return gross, quality, identity_hashes


def invoice_profile(gross):
    """Infer invoice groups from the suffix and verify their date/store consistency."""
    shape = gross.invoice_id.str.fullmatch(r"INV-[0-9]{6,}[0-9]{5}")
    rows = gross.loc[shape, ["invoice_id", "store_no", "ordered_on", "quantity"]].copy()
    rows["invoice"] = rows.invoice_id.str[:-5]
    groups = rows.groupby("invoice", sort=False).agg(
        date_count=("ordered_on", "nunique"),
        store_count=("store_no", "nunique"),
        store=("store_no", "first"),
        bottles=("quantity", "sum"),
        lines=("quantity", "size"),
    )
    good = groups.date_count.eq(1) & groups.store_count.eq(1) & groups.store.ne("")
    valid = groups[good]
    store_size = valid.groupby("store").bottles.agg(["mean", "std", "size"])
    repeated = store_size[store_size["size"] >= 6]
    return {
        "lines_matching_invoice_prefix_rule": int(shape.sum()),
        "line_share_matching_rule_percent": 100 * float(shape.mean()),
        "prefix_groups_conflicting_date_or_store": int((~good).sum()),
        "validated_invoice_groups": len(valid),
        "median_invoices_per_active_store": float(store_size["size"].median())
        if len(store_size)
        else None,
        "median_invoice_quantity_cv_per_store_with_6_invoices": (
            float((repeated["std"] / repeated["mean"]).median())
            if len(repeated)
            else None
        ),
        "median_lines_per_invoice": float(valid.lines.median()) if len(valid) else None,
    }


def aggregate(gross):
    fields = ["cents", "quantity", "lines"]
    company = gross.groupby("month")[fields].sum().reset_index()
    company["entity"] = "iowa_wholesaler"
    company["scope"] = "company"
    monthly = [company]
    for scope, col in DIMENSIONS.items():
        group = (
            gross.loc[gross[col].ne("")]
            .groupby(["month", col])[fields]
            .sum()
            .reset_index()
        )
        group = group.rename(columns={col: "entity"})
        group["scope"] = scope
        monthly.append(group)
    return pd.concat(monthly, ignore_index=True).sort_values(
        ["month", "scope", "entity"]
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--first-year", type=int, default=2019)
    args = parser.parse_args()
    start = perf_counter()
    months, years, hashes = [], {}, []
    for year in range(args.first_year, args.first_year + 5):
        path = args.directory / f"iowa-{year}.zip"
        gross, quality, ids = normalized(path, year)
        yearly = aggregate(gross)
        months.append(yearly)
        hashes.append(ids)
        if yearly["month"].nunique() != 12:
            raise ValueError(
                f"Official export lacks a complete monthly sequence in {year}"
            )
        years[year] = {
            "source_zip": path.name,
            "source_zip_bytes": path.stat().st_size,
            "source_zip_sha256": digest(path),
            **quality,
            **invoice_profile(gross),
            "monthly_gross_usd": {
                month: int(cents) / 100
                for month, cents in gross.groupby("month").cents.sum().items()
            },
            "positive_sales_days": {
                month: int(count)
                for month, count in gross.groupby("month").ordered_on.nunique().items()
            },
        }
        print(
            f"{year}: {quality['export_rows']:,} rows, {quality['gross_positive_lines']:,} positive",
            flush=True,
        )
    keys = np.concatenate(hashes)
    collisions = keys.size - np.unique(keys).size
    if collisions:
        raise ValueError(
            f"Invoice identity hash repeated across development years ({collisions})"
        )
    output = args.directory / "development-monthly.csv"
    with output.open("x", encoding="utf-8", newline="") as stream:
        pd.concat(months, ignore_index=True).to_csv(stream, index=False)
    write_json(
        args.directory / "development-source.json",
        {
            "classification": f"iowa_development_only_{args.first_year}_{args.first_year + 4}",
            "cross_year_invoice_identity_hash_collisions": int(collisions),
            "years": years,
            "monthly_panel_sha256": digest(output),
            "elapsed_seconds": round(perf_counter() - start, 3),
        },
    )


if __name__ == "__main__":
    main()
