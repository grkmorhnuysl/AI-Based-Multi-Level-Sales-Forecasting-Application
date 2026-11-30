"""Compare models of positive daily spend on the frozen product and customer cohorts."""

import numpy as np
import xgboost as xgb

from app.baselines import future_months
from app.product_window_revenue import reconcile_monthly_totals
from app.renewal_revenue import HISTORY_DAYS, forecast, main, month_start

TARGET_DAYS = 28
MARK_WINDOWS = (28, 56, 112)
LEAD_DAYS = (0, 28, 56, 112, 168, 224)


def mark_features(closed):
    history = closed[:, -MARK_WINDOWS[-1] :]
    support = (history > 0).sum(axis=1)
    scale = np.maximum(1, history.sum(axis=1) / np.maximum(1, support))
    columns = [np.log1p(scale)]
    for size in MARK_WINDOWS:
        recent = history[:, -size:]
        total = recent.sum(axis=1)
        count = (recent > 0).sum(axis=1)
        excess = np.maximum(0, recent - 2 * scale[:, None]).sum(axis=1)
        columns.extend(
            (
                count / recent.shape[1],
                total / np.maximum(1, count) / scale,
                recent.max(axis=1) / scale,
                excess / np.maximum(1, total),
            )
        )
    return np.column_stack(columns), scale


def by_lead(inputs, lead):
    return np.column_stack((inputs, np.full(len(inputs), np.log1p(lead / TARGET_DAYS))))


def training_marks(closed):
    """Train only on sale-day amounts from targets wholly within closed history."""
    rows, labels, weights = [], [], []
    max_lead = 0
    last_start = closed.shape[1] - TARGET_DAYS
    for boundary in range(84, last_start + 1, 14):
        inputs, scale = mark_features(closed[:, :boundary])
        for lead in LEAD_DAYS:
            start = boundary + lead
            if start > last_start:
                break
            target = closed[:, start : start + TARGET_DAYS]
            count = (target > 0).sum(axis=1)
            keep = count > 0
            if not keep.any():
                continue
            max_lead = max(max_lead, lead)
            rows.append(by_lead(inputs[keep], lead))
            labels.append(target[keep].sum(axis=1) / count[keep] / scale[keep])
            weights.append(np.sqrt(scale[keep] * count[keep]))
    if not rows:
        raise ValueError("Expected a closed training window with positive sale-day amounts")
    return np.concatenate(rows), np.concatenate(labels), np.concatenate(weights), max_lead


class SaleDayValueForecast:
    def __init__(self):
        self.fits = {}

    def fit(self, closed, cutoff):
        if cutoff not in self.fits:
            inputs, targets, weights, max_lead = training_marks(closed)
            matrix = xgb.DMatrix(inputs, label=targets, weight=weights, nthread=2)
            common = {
                "tree_method": "hist",
                "max_depth": 3,
                "eta": 0.06,
                "nthread": 2,
                "seed": 42,
            }
            mean = xgb.train({**common, "objective": "reg:gamma"}, matrix, num_boost_round=65)
            median = xgb.train(
                {**common, "objective": "reg:quantileerror", "quantile_alpha": 0.5},
                matrix,
                num_boost_round=65,
            )
            self.fits[cutoff] = mean, median, max_lead
        return self.fits[cutoff]

    def __call__(self, panel, start, months, reference):
        first = month_start(months[0])
        cutoff = (first - start).days
        closed = panel[:, max(0, cutoff - HISTORY_DAYS) : cutoff] / 10000
        mean, median, max_lead = self.fit(closed, cutoff)
        inputs, scale = mark_features(closed)
        breaks = [(month_start(month) - first).days for month in months]
        estimates = np.vstack([by_lead(inputs, min(lead, max_lead)) for lead in breaks])
        mean_value = np.maximum(0, mean.inplace_predict(estimates)).reshape(len(months), -1) * scale
        median_value = (
            np.maximum(0, median.inplace_predict(estimates)).reshape(len(months), -1) * scale
        )
        end = month_start(future_months(months[-1], 1)[0])
        daily, _, reference_value = forecast(panel, start, first, end)
        counts = np.add.reduceat(daily, breaks, axis=1).T
        relative = np.divide(
            mean_value, reference_value, out=np.ones_like(mean_value), where=reference_value > 0
        )
        adjustment = 0.5 + 0.5 * np.clip(relative, 0.4, 2.5)
        return {
            "renewal_unchanged_value": counts * reference_value,
            "renewal_gamma_value": counts * mean_value,
            "renewal_median_value": counts * median_value,
            "relative_gamma_value": reference * adjustment,
            "relative_gamma_value_preserve_total": reconcile_monthly_totals(
                reference * adjustment, reference
            ),
        }


if __name__ == "__main__":
    main(candidate_factory=SaleDayValueForecast)
