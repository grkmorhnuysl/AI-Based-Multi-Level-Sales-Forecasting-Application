"""Walk-forward calibration using only residuals available at each issue date."""

import numpy as np
import pandas as pd
import xgboost as xgb
from cereal_bias import adjust
from cereal_signals import issue, signals
from cereal_stability import starts
from cereal_stores import OUT, calendar, cohort, monthly, score, store_panel, trailing


def snapshot(panel, months):
    dates = calendar(panel.shape[-1])
    history = panel[:, :, dates < months[0]]
    widths = np.array([(dates == m).sum() for m in months])
    models = issue(panel, months)
    base = models["middle"]
    prior = adjust(history, widths, base)["targeted"]
    features, level = signals(history)
    sales = trailing(history, 26)[0]
    blocks = []
    for j, width in enumerate(widths):
        denom = np.maximum(base[:, j], 1)
        blocks.append(
            np.column_stack(
                [
                    features,
                    np.full(len(level), j),
                    np.full(len(level), width),
                    models["q60"][:, j] / denom,
                    level * width / denom,
                    sales.mean(1) * width / denom,
                    sales[:, -6:].mean(1) * width / denom,
                    np.isfinite(history[0, :, -26:]).mean(1),
                ]
            )
        )
    return {
        "months": months,
        "x": np.stack(blocks, axis=1),
        "base": base,
        "prior": prior,
    }


def collect(archive, cutoff):
    samples = []
    for row in archive:
        known = row["months"] < cutoff
        if not known.any():
            continue
        pred = row["base"][:, known]
        actual = row["actual"][:, known]
        mask = np.isfinite(actual) & (pred > 0)
        if mask.any():
            samples.append(
                (row["x"][:, known][mask], actual[mask] / pred[mask], pred[mask])
            )
    if not samples:
        return None
    return tuple(np.concatenate(col) for col in zip(*samples, strict=True))


def correct(current, archive):
    base = current["base"]
    prior = current["prior"]
    result = {"middle": base, "targeted": prior}
    data = collect(archive, current["months"][0])
    if data is None or len(data[1]) < 1000:
        return dict(result, learned=base, balanced=base, selective=base, bounded=base)
    x, y, weight = data
    dm = xgb.DMatrix(x, label=y, weight=weight / weight.mean(), nthread=2)
    model = xgb.train(
        {
            "objective": "reg:quantileerror",
            "quantile_alpha": 0.55,
            "max_depth": 2,
            "min_child_weight": 60,
            "eta": 0.06,
            "seed": 42,
            "nthread": 2,
        },
        dm,
        50,
    )
    f = current["x"]
    ratio = model.inplace_predict(f.reshape(-1, f.shape[-1])).reshape(base.shape)
    learned = base * (1 + 0.5 * np.clip(ratio - 1, -0.4, 0.4))
    # Preserve the previous correction's monthly budget for a matched comparison.
    total = learned.sum(0)
    scales = np.divide(prior.sum(0), total, out=np.ones_like(total), where=total > 0)
    # Learn the historical change in absolute loss for a 10% increase.
    gain = (np.abs(y - 1) - np.abs(y - 1.1)) / 0.1
    dm.set_label(gain)
    gate = xgb.train(
        {
            "objective": "reg:squarederror",
            "max_depth": 2,
            "min_child_weight": 60,
            "eta": 0.06,
            "seed": 42,
            "nthread": 2,
        },
        dm,
        50,
    )
    benefit = gate.inplace_predict(f.reshape(-1, f.shape[-1])).reshape(base.shape)
    selective = base + np.where(benefit > 0, 0.10 * base, 0)
    bounded = base + np.where(benefit > 0, np.minimum(prior - base, 0.10 * base), 0)
    return dict(
        result,
        learned=learned,
        balanced=learned * scales,
        selective=selective,
        bounded=bounded,
    )


def evaluate(panel):
    archive = []
    rows = []
    for group, months in starts():
        current = snapshot(panel, months)
        predictions = correct(current, archive)
        actual, _ = monthly(panel[0], months)
        for name, pred in predictions.items():
            metrics = score(actual, pred)
            rows.append(
                {
                    "start": str(months[0]),
                    "group": group,
                    "model": name,
                    **metrics,
                    "bias_ok": abs(metrics["bias"]) <= 10,
                    "passes": metrics["wape"] <= 30 and abs(metrics["bias"]) <= 10,
                }
            )
        archive.append(dict(current, actual=actual))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    raw = store_panel()
    panel = raw[:, cohort(raw)]
    if panel.shape[1] != 194:
        raise ValueError("Changed cohort")
    results = evaluate(panel)
    OUT.mkdir(parents=True, exist_ok=True)
    results.to_csv(OUT / "cereal-residual.csv", index=False)
    print(
        results.groupby(["group", "model"])
        .agg(
            wape=("wape", "mean"),
            bias=("bias", "mean"),
            rmse=("rmse", "mean"),
            ok=("bias_ok", "sum"),
            passed=("passes", "sum"),
        )
        .round(3)
    )
