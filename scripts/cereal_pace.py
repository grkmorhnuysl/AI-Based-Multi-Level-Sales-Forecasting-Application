"""Cereal weekly price and promotion models, local USD research."""

import hashlib

import numpy as np
import pandas as pd
from cereal_benchmark import DIGEST, OUT, SOURCE
from hurdle_gbp import measure


def weekly(last):
    with SOURCE.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != DIGEST:
            raise ValueError("Source mismatch")
    parts = []
    for frame in pd.read_csv(
        SOURCE,
        usecols=["WEEK", "UPC", "PRICE", "MOVE", "SALE", "QTY", "OK"],
        chunksize=300000,
    ):
        d = frame.loc[frame.WEEK.le(last) & frame.OK.eq(1)].copy()
        d["cash"] = d.PRICE * d.MOVE / d.QTY.where(d.QTY > 0)
        if not np.isfinite(d.cash).all() or (d.cash < 0).any():
            raise ValueError("Invalid cash")
        d["promo"] = d.cash.where(d.SALE.notna(), 0)
        d["stores"] = 1
        parts.append(
            d.groupby(["UPC", "WEEK"])[["cash", "promo", "stores", "MOVE"]].sum()
        )
    data = pd.concat(parts).groupby(level=[0, 1]).sum().unstack()
    return np.stack(
        [
            data[key].reindex(columns=range(1, last + 1)).to_numpy()
            for key in ("cash", "promo", "stores", "MOVE")
        ]
    )


def calendar(n):
    return pd.date_range("1989-09-20", periods=n, freq="7D").to_period("M")


def monthly(cash, months):
    dates = calendar(cash.shape[1])
    cols = [cash[:, dates == m] for m in months]
    if any(x.shape[1] not in (4, 5) for x in cols):
        raise ValueError("Incomplete calendar")
    return np.column_stack([x.sum(1) for x in cols]), np.array(
        [x.shape[1] for x in cols]
    )


def cohort(data):
    h, _ = monthly(data[0], pd.period_range("1990-01", periods=24, freq="M"))
    return np.isfinite(h).all(1) & ((h > 0).sum(1) >= 6)


def features(window):
    cash, promo, shops, units = window
    volume = np.maximum(1, np.median(cash, axis=1))
    regular = cash - promo
    price = cash / np.maximum(1, units)

    def summary(x):
        return np.column_stack(
            [
                np.mean(x, axis=1),
                np.std(x, axis=1),
                np.quantile(x, [0.2, 0.5, 0.8], axis=1).T,
                x[:, -3:].mean(axis=1),
            ]
        )

    return np.column_stack(
        [
            np.log(volume),
            summary(shops),
            summary(price),
            summary(cash / volume[:, None]),
            summary(regular / volume[:, None]),
            summary(promo / volume[:, None]),
            (promo > 0).mean(axis=1),
        ]
    ), volume


def rolling(history, steps, width):
    import xgboost as xgb

    samples, targets, weights = [], [], []
    for end in range(width, history.shape[2] - 3, 3):
        frame = history[:, :, end - width : end]
        mask = np.isfinite(frame[0]).all(1) & (np.nansum(frame[0], axis=1) > 0)
        if not mask.any():
            continue
        x, level = features(frame[:, mask])
        for lead in (0, 5, 12, 24, 36, 48):
            if end + lead + 4 > history.shape[2]:
                break
            target = history[0, mask, end + lead : end + lead + 4].mean(1)
            seen = np.isfinite(target)
            if seen.any():
                samples.append(np.column_stack([x[seen], np.full(seen.sum(), lead)]))
                targets.append(target[seen] / level[seen])
                weights.append(np.sqrt(level[seen]))
    w = np.concatenate(weights)
    dm = xgb.DMatrix(
        np.vstack(samples),
        label=np.concatenate(targets),
        weight=w / w.mean(),
        nthread=3,
    )
    model = xgb.train(
        {
            "objective": "reg:quantileerror",
            "quantile_alpha": 0.55,
            "seed": 42,
            "max_depth": 3,
            "eta": 0.08,
            "nthread": 3,
            "min_child_weight": 20,
        },
        dm,
        75,
    )
    current = history[:, :, -width:]
    mask = np.isfinite(current[0]).all(1)
    output = np.full((len(mask), len(steps)), np.nan)
    if mask.any():
        x, level = features(current[:, mask])
        for j, lead in enumerate(np.cumsum(steps) - steps):
            output[mask, j] = (
                np.maximum(
                    0,
                    model.inplace_predict(
                        np.column_stack([x, np.full(len(level), lead)])
                    ),
                )
                * level
                * steps[j]
            )
    return output


def propose(history, steps):
    # Use available past weeks only. Stale observations are used for fallback, never as targets.
    fallback = (
        np.array([np.median(row[np.isfinite(row)][-26:]) for row in history[0]])[
            :, None
        ]
        * steps
    )
    short = rolling(history, steps, 6)
    wide = rolling(history, steps, 26)
    short = np.where(np.isfinite(short), short, fallback)
    wide = np.where(np.isfinite(wide), wide, short)
    mix = 0.5 * (wide + fallback)
    return {
        "weekly": fallback,
        "short": short,
        "wide": wide,
        "mix": mix,
        "promo": mix * (1 + 0.75 * premium(history)),
    }


def premium(history):
    yearly = history[:, :, -52:]
    fraction = np.nansum(yearly[1], 1) / np.maximum(1, np.nansum(yearly[0], 1))
    return np.clip(fraction, 0, 0.35)[:, None]


def issue(data, months):
    dates = calendar(data.shape[2])
    before = dates < months[0]
    history = data[:, :, before]
    steps = np.array([(dates == month).sum() for month in months])
    if not np.isin(steps, [4, 5]).all():
        raise ValueError("Expected complete months")
    rates, width = monthly(
        history[0], pd.period_range(months[0] - 12, periods=12, freq="M")
    )
    rates = pd.DataFrame(rates).T.ffill().T.to_numpy() / width
    proposals = propose(history, steps)
    level = np.median(rates, axis=1)[:, None]
    proposals["median"] = np.where(
        np.isfinite(level), level * steps, proposals["weekly"]
    )
    return proposals


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    x = weekly(369)
    frozen = x[:, cohort(x)]
    if frozen.shape[1] != 194:
        raise ValueError("Unexpected cohort")
    results = []
    coverage = []
    for start in ("1992-01", "1993-01", "1995-10"):
        months = pd.period_range(start, periods=12, freq="M")
        predictions = issue(frozen, months)
        actual, _ = monthly(frozen[0], months)
        observed = np.isfinite(actual)
        history = frozen[0][:, calendar(frozen.shape[2]) < months[0]]
        wide = np.isfinite(history[:, -26:]).all(1)
        short = np.isfinite(history[:, -6:]).all(1)
        for route, rows in (("26w", wide), ("6w", short & ~wide), ("fallback", ~short)):
            mask = rows[:, None] & observed
            amount = actual[mask].sum()
            coverage.append(
                {
                    "start": start,
                    "route": route,
                    "products": int(rows.sum()),
                    "observations": int(mask.sum()),
                    "sales": amount,
                    "absolute_error": abs(
                        actual[mask] - predictions["promo"][mask]
                    ).sum(),
                }
            )
        for name, forecast in predictions.items():
            if start == "1995-10" and name not in ("promo", "median"):
                continue
            metrics = measure(actual[observed], forecast[observed])
            results.append(
                {"start": start, "name": name, "coverage": observed.mean(), **metrics}
            )
            print(
                start,
                name,
                metrics["n"],
                round(metrics["wape"], 3),
                round(metrics["bias"], 3),
            )
    pd.DataFrame(coverage).to_csv(OUT / "cereal-coverage.csv", index=False)
    pd.DataFrame(results).to_csv(OUT / "cereal-pace.csv", index=False)


if __name__ == "__main__":
    run()
