"""Closed-history, multi-horizon GBP sales experiment. Run with PYTHONPATH=backend."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from forward_gbp import forecast
from hurdle_gbp import allocate, measure

OUT = Path("artifacts/evaluations/repeat-gbp")


def read_sales():
    path = Path("data/canonical/online_retail_II.csv")
    profile = json.loads(
        path.with_suffix(".profile.json").read_text(encoding="utf-8-sig")
    )
    with path.open("rb") as stream:
        if (
            hashlib.file_digest(stream, "sha256").hexdigest()
            != profile["canonical_sha256"]
        ):
            raise ValueError("CSV checksum mismatch")
    months = pd.period_range("2009-12", periods=24, freq="M")
    if sorted(profile["coverage"]["complete_months"]) != months.astype(str).tolist():
        raise ValueError("Unexpected full months")
    data = pd.read_csv(
        path,
        usecols=["sale_date", "product_id", "customer_id", "invoice_no", "revenue"],
        dtype={"product_id": str, "customer_id": str, "invoice_no": str},
        parse_dates=["sale_date"],
    )
    data["month"] = data.sale_date.dt.to_period("M").astype(int) - months[0].ordinal
    data["units"] = (data.revenue * 10000).round().astype("int64")
    return data.loc[data.month.between(0, 23)].copy()


def state(events, values, end):
    # Rows only from the preceding four closed months. Partner = buyer or SKU.
    recent = events.loc[events.month.between(end - 4, end - 1)]
    index = values.index
    invoices = recent.groupby(["id", "invoice_no"]).units.sum().groupby(level=0)
    pairs = (
        recent.dropna(subset=["partner"])
        .groupby(["id", "partner"])
        .agg(times=("invoice_no", "nunique"), cash=("units", "sum"))
    )
    days = recent[["id", "sale_date"]].drop_duplicates().sort_values("sale_date")
    intervals = days.groupby("id").sale_date.diff().dt.days.groupby(days.id)
    dates = days.groupby("id").sale_date
    stop = pd.Timestamp("2009-12-01") + pd.DateOffset(months=end)
    f = pd.DataFrame(index=index)
    f["gap"] = (stop - dates.max()).dt.days
    f["age"] = (stop - dates.min()).dt.days
    f["typical_gap"] = intervals.median()
    f["gap_sd"] = intervals.std()
    f["days"] = dates.size()
    f["invoices"] = invoices.size()
    f["buyers_or_items"] = pairs.groupby(level=0).size()
    cash = invoices.sum()
    f["bulk"] = invoices.max() / cash
    f["typical"] = invoices.median() / cash
    f["concentration"] = pairs.cash.groupby(level=0).max() / cash
    f["repeat"] = pairs.cash.where(pairs.times >= 2, 0).groupby(level=0).sum() / cash
    f["lapse"] = f.gap / f.typical_gap
    history = values.iloc[:, end - 4 : end].to_numpy(float)
    scale = history.mean(1)
    norm = history / np.maximum(1, scale[:, None])
    return np.column_stack([norm, np.log1p(scale), f.to_numpy()]), scale


def fit(events, values, company, horizon, cohort):
    end = len(company)
    if (
        values.shape[1] != end
        or end < 12
        or not 1 <= horizon <= 12
        or (company <= 0).any()
    ):
        raise ValueError("Expected aligned complete history")
    samples, targets, weights = [], [], []
    for origin in range(4, end):
        features, level = state(events, values, origin)
        mask = level > 0
        # Training population includes all active series at each origin.
        for lead in range(1, min(12, end - origin) + 1):
            target = origin + lead - 1
            base = level[mask] * company[target] / company[origin - 4 : origin].mean()
            samples.append(np.column_stack([features[mask], np.full(mask.sum(), lead)]))
            targets.append(values.iloc[mask, target].to_numpy() / base)
            weights.append(np.sqrt(base))
    w = np.concatenate(weights)
    dm = xgb.DMatrix(
        np.vstack(samples),
        label=np.concatenate(targets),
        weight=w / w.mean(),
        nthread=3,
    )
    current, scale = state(events, values, end)
    preds = []
    for loss in (0.5, 0.75):
        model = xgb.train(
            {
                "objective": "reg:quantileerror",
                "quantile_alpha": loss,
                "eta": 0.06,
                "max_depth": 3,
                "nthread": 3,
                "seed": 42,
                "reg_lambda": 5,
            },
            dm,
            75,
        )
        preds.append(
            np.column_stack(
                [
                    model.inplace_predict(
                        np.column_stack([current[cohort], np.full(cohort.sum(), h)])
                    )
                    for h in range(1, horizon + 1)
                ]
            )
        )
    hist = values.to_numpy(float)[cohort]
    raw = np.maximum(0, (preds[0] + preds[1]) / 2) * scale[cohort, None]
    raw += 0.05 * hist.mean(1)[:, None]
    return raw


def best_rescale(actual, profile):
    """Retrospective diagnostic only. Per-series weighted median multiplier."""
    ratio = np.divide(
        actual, profile, out=np.zeros_like(actual, dtype=float), where=profile > 0
    )
    order = ratio.argsort(axis=1)
    weights = np.take_along_axis(profile, order, axis=1)
    pos = (weights.cumsum(1) >= weights.sum(1)[:, None] / 2).argmax(1)
    return (
        profile
        * np.take_along_axis(ratio, order, axis=1)[np.arange(len(pos)), pos, None]
    )


def invoice_profile(events, keys, end, horizon, company):
    # Separate incidence from ticket size, using only historical invoices.
    events = events.loc[events.month.between(end - 12, end - 1)]
    lines = events.groupby(["id", "month", "invoice_no"]).units.sum()
    counts = lines.groupby(level=[0, 1]).size().unstack(fill_value=0)
    counts = counts.reindex(
        index=keys, columns=range(end - 12, end), fill_value=0
    ).to_numpy(float)
    recent = lines[lines.index.get_level_values(1) >= end - 4]
    typical = lines.groupby(level=0).median().reindex(keys, fill_value=0).to_numpy()
    total = lines.groupby(level=0).sum().reindex(keys, fill_value=0).to_numpy()
    current = recent.groupby(level=0).sum().reindex(keys, fill_value=0).to_numpy()
    long = total / np.maximum(1, counts.sum(1))
    ticket = (current + 5 * long) / (counts[:, -4:].sum(1) + 5)
    ticket = 0.5 * ticket + 0.3 * long + 0.2 * typical
    normalized = counts / company[None, -12:]
    baseline = (
        0.5 * normalized[:, -3:].mean(1)
        + 0.3 * normalized[:, -6:].mean(1)
        + 0.2 * normalized.mean(1)
    )
    profile = 0.8 * baseline[:, None] + 0.2 * normalized[:, :horizon]
    return profile * ticket[:, None]


def bulk_profile(events, keys, end, horizon, company):
    # Excess above three median invoices is pooled across the whole year.
    past = events.loc[events.month.between(end - 12, end - 1) & events.id.isin(keys)]
    bills = past.groupby(["id", "month", "invoice_no"]).units.sum()
    cap = 3 * bills.groupby(level=0).transform("median")
    normal = bills.clip(upper=cap)
    excess = bills - normal

    def monthly(x):
        return (
            x.groupby(level=[0, 1])
            .sum()
            .unstack(fill_value=0)
            .reindex(index=keys, columns=range(end - 12, end), fill_value=0)
            .to_numpy(float)
            / company[None, -12:]
        )

    regular = monthly(normal)
    bulk = monthly(excess)
    level = 0.5 * regular[:, -6:].mean(1) + 0.5 * regular.mean(1)
    # Shrink isolated spikes more strongly than repeated bulk purchases.
    activity = (bulk > 0).sum(1)
    tail = bulk.mean(1) * activity / (activity + 2)
    return (0.75 * level + tail)[:, None] + 0.25 * regular[:, :horizon]


def issue(events, values, company, end, horizon, scope):
    history = values.iloc[:, :end]
    known = history.sum(axis=1) > 0
    history = history.loc[known]
    cohort = (
        (history.iloc[:, 0] > 0) & (history.iloc[:, :12].gt(0).sum(axis=1) >= 6)
    ).to_numpy()
    hist = history.to_numpy(float)[cohort]
    budget = forecast(hist, horizon, scope, company[:end])
    raw = fit(events.loc[events.month < end], history, company[:end], horizon, cohort)
    repeat = allocate(raw, budget)
    last = hist[:, -12:]
    # Shrink item-specific calendar peaks, limiting influence of a single large sale.
    seasonal = last[:, :horizon] / np.maximum(1, last.mean(axis=1)[:, None])
    adjusted = allocate(raw * np.clip(0.8 + 0.2 * seasonal, 0.8, 1.5), budget)
    frequency = allocate(
        invoice_profile(events, history.index[cohort], end, horizon, company[:end]),
        budget,
    )
    bulk = allocate(
        bulk_profile(events, history.index[cohort], end, horizon, company[:end]), budget
    )
    return history.index[cohort], {
        "bulk": bulk,
        "frequency": frequency,
        "xgb": budget,
        "repeat": repeat,
        "calendar": adjusted,
        "blend": (adjusted + budget) / 2,
    }


def run():
    data = read_sales()
    company = data.groupby("month").units.sum().to_numpy(float)
    scores = []
    breakdown = []
    diagnostics = []
    stability = []
    for scope, partner in (("product", "customer"), ("customer", "product")):
        events = data.rename(
            columns={scope + "_id": "id", partner + "_id": "partner"}
        ).dropna(subset=["id"])
        values = events.groupby(["id", "month"]).units.sum().unstack(fill_value=0)
        for end in range(12, 19):
            keys, candidates = issue(events, values, company, end, 24 - end, scope)
            actual = values.loc[keys].iloc[:, end:].to_numpy(float) / 10000
            if len(keys) != {"product": 2403, "customer": 395}[scope]:
                raise ValueError("Cohort mismatch")
            if end == 12:
                bills = (
                    events.loc[events.id.isin(keys)]
                    .groupby(["id", "month", "invoice_no"])
                    .units.sum()
                )
                counts = (
                    bills.groupby(level=[0, 1])
                    .size()
                    .unstack(fill_value=0)
                    .loc[keys]
                    .to_numpy()
                )
                typical = (
                    values.loc[keys].iloc[:, :12].sum(axis=1).to_numpy()
                    / 10000
                    / counts[:, :12].sum(1)
                )
                large = (
                    bills.groupby(level=[0, 1])
                    .max()
                    .unstack(fill_value=0)
                    .loc[keys]
                    .iloc[:, 12:]
                    .to_numpy()
                    / 10000
                )
                for method in ("calendar", "xgb"):
                    pred = candidates[method] / 10000
                    err = abs(actual - pred)
                    dominant = (actual > 0) & (large >= 0.5 * actual)
                    diagnostics.append(
                        {
                            "scope": scope,
                            "method": method,
                            "scale_floor": measure(actual, best_rescale(actual, pred))[
                                "wape"
                            ],
                            "exact_count": measure(
                                actual, typical[:, None] * counts[:, 12:]
                            )["wape"],
                            "dominant_error_pct": 100 * err[dominant].sum() / err.sum(),
                            "zero_error_pct": 100 * err[actual == 0].sum() / err.sum(),
                            "known_sales_mask": measure(actual, pred * (actual > 0))[
                                "wape"
                            ],
                        }
                    )

            for name, amount in candidates.items():
                pred = np.rint(amount) / 10000
                stability.append(
                    {
                        "scope": scope,
                        "end": end,
                        "method": name,
                        **measure(actual[:, :6], pred[:, :6]),
                    }
                )
                if end == 12:
                    volume = values.loc[keys].iloc[:, :end]
                    groups = {
                        "high": volume.sum(axis=1) >= volume.sum(axis=1).quantile(0.9),
                        "sparse": volume.gt(0).sum(axis=1) <= 0.6 * end,
                    }
                    for label, mask in groups.items():
                        breakdown.append(
                            {
                                "scope": scope,
                                "segment": label,
                                "method": name,
                                **measure(actual[mask], pred[mask]),
                            }
                        )
                for lead in range(25 - end):
                    part = slice(lead - 1, lead) if lead else slice(None)
                    metrics = measure(actual[:, part], pred[:, part])
                    scores.append(
                        {
                            "scope": scope,
                            "months": 24 - end,
                            "method": name,
                            "lead": lead,
                            **metrics,
                        }
                    )
                    if not lead and end in (12, 18):
                        print(
                            scope,
                            24 - end,
                            name,
                            round(metrics["wape"], 3),
                            round(metrics["bias"], 3),
                            flush=True,
                        )
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(diagnostics).to_csv(OUT / "diagnostics.csv", index=False)
    pd.DataFrame(stability).to_csv(OUT / "stability.csv", index=False)
    pd.DataFrame(breakdown).to_csv(OUT / "segments.csv", index=False)
    pd.DataFrame(scores).to_csv(OUT / "scores.csv", index=False)


if __name__ == "__main__":
    run()
