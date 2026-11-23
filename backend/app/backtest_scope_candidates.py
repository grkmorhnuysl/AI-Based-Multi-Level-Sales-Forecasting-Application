"""Small fixed candidate set for dense and intermittent revenue research."""

from app.backtest import fixed_origin_rows
from app.baselines import Baseline
from app.forecast_metrics import compare
from app.forecast_promotion import REFERENCE
from app.revenue_exploration import predict as predict_existing


def damped_trend(training, horizon):
    values = list(training.values())
    if len(values) < 12:
        raise ValueError("Damped trend requires at least twelve months")
    alpha, beta, phi = 0.3, 0.1, 0.9
    level, trend = values[0], 0
    for value in values[1:]:
        previous_level = level
        level = alpha * value + (1 - alpha) * (level + phi * trend)
        trend = beta * (level - previous_level) + (1 - beta) * phi * trend
    return [
        max(0, round(level + trend * sum(phi**i for i in range(1, step + 1))))
        for step in range(1, horizon + 1)
    ]


def sba(training, horizon):
    alpha = 0.2
    amount, interval = 0, 0
    elapsed = 0
    for value in training.values():
        elapsed += 1
        if value > 0:
            amount = amount + alpha * (value - amount) if interval else value
            interval = interval + alpha * (elapsed - interval) if interval else elapsed
            elapsed = 0
    estimate = round((1 - alpha / 2) * amount / interval) if interval else 0
    return [estimate] * horizon


def compare_scope_candidates(snapshot, scope, entities, fit, scoring, *, experiment_id):
    def predict(training, horizon):
        methods = {REFERENCE: Baseline.fit(REFERENCE, training).forecast(horizon)}
        if scope in {"company", "country"}:
            methods["ets_damped"] = damped_trend(training, horizon)
        else:
            methods.update(
                {"sba": sba(training, horizon), "tsb": predict_existing("tsb", training, horizon)}
            )
        return methods

    rows = fixed_origin_rows(
        snapshot, scope, entities, fit, scoring, predict, experiment_id=experiment_id
    )
    return {name: compare(rows[REFERENCE], observations) for name, observations in rows.items()}
