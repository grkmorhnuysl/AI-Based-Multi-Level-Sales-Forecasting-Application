"""Re-run frozen cereal forecasts on matched historical origins. No tuning."""

import cereal_gap
import cereal_pace
import cereal_seasonal
import cereal_signals
import cereal_stores
import numpy as np
import pandas as pd
from cereal_stores import OUT, calendar, monthly, score

DEST = OUT / "stability"


def forecasts(panel, months):
    history = panel[:, :, calendar(panel.shape[2]) < months[0]]
    widths = np.array([(calendar(panel.shape[2]) == month).sum() for month in months])
    models = cereal_pace.issue(panel[:4], months)
    candidates = {name: models[name] for name in ("median", "promo")}
    candidates["recency"] = cereal_gap.forecast(history[0], widths)["recency"]
    candidates.update(cereal_stores.issue(panel, months))
    candidates.update(cereal_signals.issue(panel, months))
    candidates.update(cereal_seasonal.predict(panel, months))
    return candidates


def starts():
    for group, first, last in [
        ("early", "1992-01", "1993-09"),
        ("late", "1995-10", "1996-05"),
    ]:
        for start in pd.period_range(first, last, freq="M"):
            yield group, pd.period_range(start, periods=12, freq="M")
    yield "six", pd.period_range("1996-11", periods=6, freq="M")


def compare(actual, predictions, keep):
    rows = []
    for name, pred in predictions.items():
        if (
            pred.shape != actual.shape
            or not np.isfinite(pred).all()
            or (pred < 0).any()
        ):
            raise ValueError("All models must forecast every product and month")
        metrics = score(actual, pred)
        reduced = score(actual[keep], pred[keep])
        rows.append(
            {
                "model": name,
                **metrics,
                "without_top10": reduced["wape"],
                "passes": metrics["wape"] <= 30 and abs(metrics["bias"]) <= 10,
                "strict": metrics["wape"] <= 30 and abs(metrics["bias"]) <= 5,
            }
        )
    return rows


def run():
    raw = cereal_stores.store_panel()
    panel = raw[:, cereal_stores.cohort(raw)]
    if panel.shape[1] != 194:
        raise ValueError("Changed cohort")
    dates = calendar(panel.shape[-1])
    rows = []
    errors = []
    for group, months in starts():
        start = str(months[0])
        history = panel[0][:, dates < months[0]]
        ranking = np.argsort(-np.nansum(history[:, -52:], axis=1), kind="stable")
        predictions = forecasts(panel, months)
        actual, _ = monthly(panel[0], months)
        for row in compare(actual, predictions, ranking[10:]):
            name = row["model"]
            rows.append({"group": group, "start": start, **row})
            errors.append(
                np.stack(
                    [
                        np.nansum(actual, axis=1),
                        np.nansum(abs(predictions[name] - actual), axis=1),
                    ]
                )
            )
        print(group, start, flush=True)
    DEST.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame(rows)
    frame.to_csv(DEST / "origins.csv", index=False)
    np.save(DEST / "errors.npy", np.stack(errors))
    summarize(frame, np.stack(errors))


def summarize(frame, errors):
    summary = []
    rng = np.random.default_rng(42)
    n = errors.shape[-1]
    # Shared resampling weights preserve each product's entire path across origins.
    weights = rng.multinomial(n, np.ones(n) / n, size=2000).T
    for group, period in frame.groupby("group"):
        refs = period[period.model == "promo"].sort_values("start")
        for name, series in period.groupby("model"):
            series = series.sort_values("start")
            if not np.array_equal(
                series[["start", "n"]].values, refs[["start", "n"]].values
            ):
                raise ValueError("Unmatched comparisons")
            current = errors[series.index]
            reference = errors[refs.index]
            diff = current[:, 1] - reference[:, 1]
            total = current[:, 0] @ weights
            sampled = (100 * (diff @ weights) / total).mean(0)
            delta = series.wape.to_numpy() - refs.wape.to_numpy()
            summary.append(
                {
                    "group": group,
                    "model": name,
                    "origins": len(series),
                    "wape": series.wape.mean(),
                    "sd": series.wape.std(ddof=0),
                    "worst": series.wape.max(),
                    "worst_start": series.loc[series.wape.idxmax(), "start"],
                    "bias": series.bias.mean(),
                    "mean_abs_bias": series.bias.abs().mean(),
                    "rmse": series.rmse.mean(),
                    "passes": series.passes.sum(),
                    "strict": series.strict.sum(),
                    "bias_ok": (series.bias.abs() <= 10).sum(),
                    "wins": (delta < 0).sum(),
                    "delta": delta.mean(),
                    "lower": np.quantile(sampled, 0.025),
                    "upper": np.quantile(sampled, 0.975),
                    "without_top10": series.without_top10.mean(),
                    "wins_without_top10": (
                        series.without_top10.to_numpy() < refs.without_top10.to_numpy()
                    ).sum(),
                }
            )
    pd.DataFrame(summary).to_csv(DEST / "summary.csv", index=False)


if __name__ == "__main__":
    run()
