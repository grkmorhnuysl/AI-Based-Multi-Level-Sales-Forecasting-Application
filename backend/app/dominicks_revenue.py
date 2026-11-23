"""Calendar-month USD research using the Dominick's daily grocery register file."""

import argparse
import hashlib
import json
from calendar import monthrange
from collections import Counter, defaultdict
from pathlib import Path

from app.baselines import future_months
from app.forecast_metrics import ForecastObservation, compare
from app.forecast_promotion import CANDIDATES, REFERENCE, predict_candidates


def source_hash(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def dates_on(frame):
    import pandas as pd

    values = frame["date"]
    if pd.api.types.is_datetime64_any_dtype(values):
        return values
    tokens = values.astype(str).str.strip()
    return pd.to_datetime(
        tokens.where(tokens.str.fullmatch(r"[0-9]{6}")), format="%y%m%d", errors="coerce"
    )


def partition(frame):
    """Choose 36 full calendar months by date coverage alone."""
    dates = dates_on(frame)
    groups = defaultdict(Counter)
    for store, day in zip(frame["store"], dates, strict=True):
        if day == day and 1988 <= day.year <= 1997:
            groups[int(store), day.strftime("%Y-%m")][day.day] += 1
    complete = defaultdict(set)
    for (store, month), days in groups.items():
        year, number = map(int, month.split("-"))
        if len(days) == monthrange(year, number)[1] and all(count == 1 for count in days.values()):
            complete[store].add(month)
    choices = []
    for store, covered in complete.items():
        for end in sorted(covered, reverse=True):
            year, month = map(int, end.split("-"))
            months = future_months(f"{year - 3:04d}-{month:02d}", 36)
            if set(months) <= covered:
                choices.append((end, -store, months))
                break
    if not choices:
        raise ValueError("No store has 36 consecutive fully observed calendar months")
    _, negative_store, months = max(choices)
    return -negative_store, months


def monthly(frame, store, months):
    import pandas as pd

    dates = dates_on(frame)
    labels = dates.dt.strftime("%Y-%m")
    keep = (frame["store"] == store) & labels.isin(months)
    values = pd.to_numeric(frame.loc[keep, "grocery"], errors="raise")
    if values.isna().any() or (values < 0).any() or dates[keep].duplicated().any():
        raise ValueError("Invalid grocery revenue or duplicate store day")
    amounts = values.groupby(labels[keep]).sum()
    if set(amounts.index) != set(months):
        raise ValueError("Monthly coverage does not match the planned split")
    return {month: round(float(amounts[month]) * 10_000) for month in months}


def evaluate(actuals, forecasts, months, origin, stage):
    rows = {
        name: [
            ForecastObservation(
                "dominicks-grocery-usd",
                stage,
                "store",
                "grocery",
                origin,
                month,
                i,
                actuals[month] / 10_000,
                prediction / 10_000,
                "USD",
            )
            for i, (month, prediction) in enumerate(zip(months, predictions, strict=True), 1)
        ]
        for name, predictions in forecasts.items()
    }
    return {name: compare(rows[REFERENCE], values) for name, values in rows.items()}


def write(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")


def main():
    import pandas as pd

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("select", "test"))
    parser.add_argument("stata", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    def load(columns):
        return pd.read_stata(args.stata, columns=columns, convert_categoricals=False)

    source = source_hash(args.stata)
    code = source_hash(Path(__file__))
    date_columns = ["date", "store"]
    selection = args.output / "selection.json"
    if args.stage == "select":
        store, months = partition(load(date_columns))
        dev = monthly(load([*date_columns, "grocery"]), store, months[:24])
        train = {month: dev[month] for month in months[:12]}
        validation = evaluate(
            dev, predict_candidates(train, 12), months[12:24], months[11], "validation"
        )
        selected = min(CANDIDATES, key=lambda name: validation[name]["candidate"]["mae"])
        full_forecast = predict_candidates(dev, 12)
        args.output.mkdir(parents=True)
        write(
            selection,
            {
                "source_sha256": source,
                "code_sha256": code,
                "scope": "store_grocery",
                "unit": "USD",
                "store": store,
                "months": months,
                "selected": selected,
                "validation": validation,
                "forecasts": {name: full_forecast[name] for name in (REFERENCE, selected)},
            },
        )
        print(f"Coverage: {months[0]} to {months[-1]} (36 months); selection locked.")
    else:
        locked = json.loads(selection.read_bytes())
        if locked["source_sha256"] != source or locked["code_sha256"] != code:
            raise ValueError("The source or experiment code changed after validation")
        write(args.output / "test-receipt.json", {"selection_sha256": source_hash(selection)})
        months = locked["months"]
        actuals = monthly(load([*date_columns, "grocery"]), locked["store"], months[24:])
        result = evaluate(actuals, locked["forecasts"], months[24:], months[23], "test")
        write(
            args.output / "test.json",
            {
                "classification": "project_held_out",
                "comparisons": result,
                "selected": locked["selected"],
                "promotion": "not_applicable_research_scope",
            },
        )


if __name__ == "__main__":
    main()
