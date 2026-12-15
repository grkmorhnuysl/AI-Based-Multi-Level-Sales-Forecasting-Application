"""Fixed-origin spike probabilities. Future campaigns are scoring data only."""

import numpy as np
import pandas as pd
import xgboost as xgb
from cereal_signals import issue, signals
from cereal_stability import starts
from cereal_stores import OUT, calendar, cohort, monthly, score, store_panel, trailing


def features(history):
    cash, promo = trailing(history, 26)[:2]
    level = np.median(cash, axis=1)
    marked = (promo >= 0.25 * cash) & (cash > 0)
    spikes = cash > 1.5 * level[:, None]
    extra = []
    for event in (marked, spikes, marked & spikes):
        extra.extend(
            [
                event.mean(1),
                event[:, -6:].mean(1),
                np.where(event.any(1), event[:, ::-1].argmax(1), 26),
            ]
        )
        for lag in (4, 8, 13):
            extra.append((event[:, lag:] & event[:, :-lag]).mean(1))
    return np.column_stack([signals(history)[0], *extra]), level


def design(x, lead, width):
    return np.column_stack([x, np.full(len(x), lead), np.full(len(x), width)])


def train(history):
    dates = calendar(history.shape[-1])
    months = dates.unique()[1:-1]
    xs, ys = [], []
    for i, start in enumerate(months):
        past = history[:, :, dates < start]
        ok = np.isfinite(past[0]).sum(1) >= 26
        if not ok.any():
            continue
        x, level = features(past[:, ok])
        for lead, target in enumerate(months[i : i + 12]):
            cash = history[0, ok][:, dates == target]
            avg = cash.mean(1)
            valid = np.isfinite(avg) & (level > 0)
            if valid.any():
                xs.append(design(x[valid], lead, cash.shape[1]))
                ys.append(avg[valid] > 1.5 * level[valid])
    y = np.concatenate(ys).astype(float)
    dm = xgb.DMatrix(np.vstack(xs), label=y, nthread=2)
    model = xgb.train(
        {
            "objective": "binary:logistic",
            "max_depth": 3,
            "eta": 0.08,
            "min_child_weight": 30,
            "seed": 42,
            "nthread": 2,
        },
        dm,
        60,
    )
    return model, y.mean()


def predict(panel, months):
    dates = calendar(panel.shape[-1])
    history = panel[:, :, dates < months[0]]
    widths = np.array([(dates == m).sum() for m in months])
    model, prior = train(history)
    x, level = features(history)
    p = np.column_stack(
        [model.inplace_predict(design(x, i, w)) for i, w in enumerate(widths)]
    )
    base = issue(panel, months)["middle"]
    bump = np.where(level[:, None] > 0, np.clip(0.5 * (p - prior), 0, 0.2), 0)
    raised = base * (1 + bump)
    total = raised.sum(0)
    fixed = raised * np.divide(
        base.sum(0), total, out=np.ones_like(total), where=total > 0
    )
    return (
        {"middle": base, "risk": raised, "share": fixed},
        p,
        prior,
        level[:, None] * widths,
    )


def diagnose(actual, promo, level, p, prior, base):
    known = np.isfinite(actual) & (level > 0)
    spike = actual > 1.5 * level
    event = (promo >= 0.25 * actual) & (actual > 0)
    error = np.abs(actual - base)
    missed = np.maximum(actual - base, 0)

    def pct(mask, loss):
        return 100 * loss[known & mask].sum() / loss[known].sum()

    return {
        "n": known.sum(),
        "spike_pct": 100 * spike[known].mean(),
        "spike_error": pct(spike, error),
        "campaign_error": pct(event, error),
        "joint_error": pct(event & spike, error),
        "spike_shortfall": pct(spike, missed),
        "brier": np.mean((p[known] - spike[known]) ** 2),
        "constant_brier": np.mean((prior - spike[known]) ** 2),
    }


def run():
    raw = store_panel()
    panel = raw[:, cohort(raw)]
    if panel.shape[1] != 194:
        raise ValueError("Unexpected cohort")
    rows, diagnostics = [], []
    for group, months in starts():
        models, p, prior, level = predict(panel, months)
        actual, _ = monthly(panel[0], months)
        promo, _ = monthly(panel[1], months)
        meta = {"group": group, "start": str(months[0])}
        diagnostics.append(
            {**meta, **diagnose(actual, promo, level, p, prior, models["middle"])}
        )
        for name, pred in models.items():
            metrics = score(actual, pred)
            rows.append(
                {
                    **meta,
                    "model": name,
                    **metrics,
                    "passes": metrics["wape"] <= 30 and abs(metrics["bias"]) <= 10,
                }
            )
    OUT.mkdir(exist_ok=True, parents=True)
    pd.DataFrame(rows).to_csv(OUT / "cereal-spikes.csv", index=False)
    pd.DataFrame(diagnostics).to_csv(OUT / "cereal-spike-diagnostics.csv", index=False)


if __name__ == "__main__":
    run()
