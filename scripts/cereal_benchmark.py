"""USD category benchmark. Forecast total recorded revenue per UPC, grouped by week end."""

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
from hurdle_gbp import measure, predict, train

SOURCE = Path("data/raw/dominicks/wcer-csv.zip")
DIGEST = "2d4a59f88e4b97257c566f7c62fcccfdf9d5971891a617316ab21ea61c8d24c2"
OUT = Path("artifacts/evaluations/repeat-gbp")


def load():
    with SOURCE.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != DIGEST:
            raise ValueError("Unexpected cereal archive")
    dates = pd.date_range("1989-09-20", periods=261, freq="7D")
    calendar = pd.Series(dates.to_period("M"), index=np.arange(1, 262))
    months = pd.period_range("1990-01", periods=48, freq="M")
    calendar = calendar[calendar.isin(months)]
    parts = []
    for rows in pd.read_csv(
        SOURCE, usecols=["UPC", "WEEK", "MOVE", "PRICE", "QTY", "OK"], chunksize=250000
    ):
        rows = rows.loc[rows.WEEK.isin(calendar.index) & rows.OK.eq(1)].copy()
        rows["sales"] = rows.PRICE * rows.MOVE / rows.QTY.where(rows.QTY > 0)
        if not np.isfinite(rows.sales).all() or (rows.sales < 0).any():
            raise ValueError("Invalid sales")
        parts.append(rows.groupby(["UPC", "WEEK"]).sales.sum())
    weekly = pd.concat(parts).groupby(level=[0, 1]).sum().unstack()
    missing = sorted(set(calendar.index) - set(weekly.columns))
    if missing != [219]:
        raise ValueError("Unexpected weekly coverage")
    weekly = weekly.reindex(columns=calendar.index)
    # Unknown weeks are missing, even for a product that has been discontinued.
    counts = calendar.value_counts().reindex(months).to_numpy()
    monthly = weekly.T.groupby(calendar).sum().T
    valid = weekly.T.groupby(calendar).count().T.eq(counts, axis=1)
    return monthly.where(valid).to_numpy(), counts


def candidates(history, counts, future):
    rate = history / counts
    base = np.median(rate[:, -12:], axis=1, keepdims=True)
    return {
        "seasonal": history[:, -12:],
        "median": base * future,
        "blend": (0.75 * base + 0.25 * rate[:, -12:]) * future,
        "hurdle": predict(train(rate), rate, 12) * future,
    }


def run():
    sales, counts = load()
    hist = sales[:, :24]
    eligible = np.isfinite(hist).all(1) & ((hist > 0).sum(1) >= 6)
    frozen = sales[eligible]
    print("Eligible", len(frozen), flush=True)
    results = []
    selected = None
    for end in (24, 36):
        history = frozen[:, :end]
        # Fill missing training entries only with earlier observations.
        history = pd.DataFrame(history).T.ffill().T.to_numpy()
        proposals = candidates(history, counts[:end], counts[end : end + 12])
        actual = frozen[:, end : end + 12]
        mask = np.isfinite(actual)
        if not mask.any():
            raise ValueError("No complete observations")
        for name, pred in proposals.items():
            if selected and name not in ("seasonal", selected):
                continue
            score = measure(actual[mask], pred[mask])
            results.append(
                {
                    "start": 1990 + end // 12,
                    "name": name,
                    "eligible": len(frozen),
                    "coverage": mask.mean(),
                    **score,
                }
            )
            print(
                name,
                round(score["wape"], 3),
                round(score["bias"], 3),
                mask.mean(),
                flush=True,
            )
        if selected is None:
            selected = min(results, key=lambda x: (abs(x["bias"]) > 10, x["wape"]))[
                "name"
            ]
            print("Locked", selected, flush=True)
    OUT.mkdir(exist_ok=True, parents=True)
    pd.DataFrame(results).to_csv(OUT / "cereal.csv", index=False)


if __name__ == "__main__":
    run()
