"""Build observed Iowa development item-months only, without opening test data."""

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd

RAW = Path("data/raw/iowa")
OUT = Path("artifacts/evaluations/astra/iowa")
YEARS = tuple(range(2012, 2017))
FIELDS = [
    "item_no",
    "ordered_on",
    "store_no",
    "sales_bottles",
    "sales_dollars",
    "invoice_id",
]


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build(year):
    if year not in YEARS:
        raise ValueError("Only development years are allowed")
    archive = RAW / f"{year}.zip"
    meta = {"year": year, "source_sha256": digest(archive), "parts": {}}
    pieces = []
    with ZipFile(archive) as z:
        for part in z.infolist():
            if not part.filename.lower().endswith(".csv"):
                continue
            if part.filename in meta["parts"]:
                raise ValueError("Repeated part name")
            with z.open(part) as stream:
                frame = pd.read_csv(
                    stream,
                    usecols=FIELDS,
                    encoding="latin1",
                    keep_default_na=False,
                    na_values=[""],
                    dtype={c: "str" for c in FIELDS[:3] + ["invoice_id"]},
                )
            pieces.append(frame)
            meta["parts"][part.filename] = {
                "rows": len(frame),
                "crc32": f"{part.CRC:08x}",
            }
    if not pieces:
        raise ValueError("No CSV parts in archive")
    data = pd.concat(pieces, ignore_index=True)
    del pieces, frame
    if data.item_no.isna().any() or data.ordered_on.isna().any():
        raise ValueError("Unassignable item or date")
    dates = pd.to_datetime(data.pop("ordered_on"), format="%Y-%m-%d", errors="raise")
    if not dates.dt.year.eq(year).all() or dates.dt.month.nunique() != 12:
        raise ValueError("Unexpected year or missing calendar month")
    data["month"] = dates.dt.to_period("M")
    invoice = data.pop("invoice_id")
    cash = pd.to_numeric(data.sales_dollars, errors="raise")
    units = pd.to_numeric(data.sales_bottles, errors="raise")
    if np.isinf(cash).any() or np.isinf(units).any():
        raise ValueError("Nonfinite amount")
    data["gross"] = cash.clip(lower=0)
    data["returns"] = -cash.clip(upper=0)
    data["missing"] = cash.isna()
    data["unknown_units"] = units.isna()
    data["sales_bottles"] = units
    data["sales_dollars"] = cash
    out = (
        data.groupby(["item_no", "month"])
        .agg(
            cash=("sales_dollars", "sum"),
            units=("sales_bottles", "sum"),
            stores=("store_no", "nunique"),
            gross=("gross", "sum"),
            returns=("returns", "sum"),
            missing=("missing", "sum"),
            rows=("missing", "size"),
            unknown_units=("unknown_units", "sum"),
        )
        .reset_index()
        .rename(columns={"item_no": "item"})
    )
    if (
        out.rows.sum() != len(data)
        or not np.allclose(out.cash, out.gross - out.returns, rtol=1e-12, atol=1e-7)
        or not np.isclose(out.cash.sum(), cash.sum(), rtol=1e-12)
    ):
        raise ValueError("Aggregation mismatch")
    out.loc[out.missing > 0, "cash"] = np.nan
    out.loc[out.pop("unknown_units") > 0, "units"] = np.nan
    meta.update(
        rows=len(data),
        items=int(out.item.nunique()),
        item_months=len(out),
        first_date=str(dates.min().date()),
        last_date=str(dates.max().date()),
        days_by_month={
            str(k): int(v) for k, v in dates.groupby(data.month).nunique().items()
        },
        missing_store=int(data.store_no.isna().sum()),
        missing_units=int(units.isna().sum()),
        missing_amount=int(cash.isna().sum()),
        affected_months=int(out.cash.isna().sum()),
        missing_invoice=int(invoice.isna().sum()),
        duplicate_invoice_rows=int(invoice.dropna().duplicated().sum()),
        zero_rows=int(cash.eq(0).sum()),
        negative_rows=int(cash.lt(0).sum()),
        negative_months=int(out.cash.lt(0).sum()),
        zero_months=int(out.cash.eq(0).sum()),
        gross=float(out.gross.sum()),
        returns=float(out.returns.sum()),
        known_net=float(cash.sum()),
        code_sha256=digest(Path(__file__)),
        pandas=pd.__version__,
        numpy=np.__version__,
    )
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{year}.csv"
    temp = path.with_suffix(".csv.tmp")
    out.to_csv(temp, index=False, float_format="%.15g")
    meta["output_sha256"] = digest(temp)
    temp.replace(path)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(meta, indent=2, allow_nan=False) + "\n", encoding="utf8")
    tmp.replace(path.with_suffix(".json"))
    print(meta, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("years", nargs="+", choices=YEARS, type=int)
    for year in parser.parse_args().years:
        build(year)
