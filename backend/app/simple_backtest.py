"""Compare a fixed set of simple revenue candidates without changing v1 selection."""

from app.backtest import fixed_origin_rows
from app.baselines import Baseline
from app.forecast_metrics import compare, diagnostics
from app.forecast_promotion import CANDIDATES, REFERENCE, predict_candidates
from app.revenue_exploration import METHODS, predict

EXTRA_METHODS = tuple(method for method in METHODS if method != REFERENCE)
SIMPLE_METHODS = (*CANDIDATES, "naive", *EXTRA_METHODS)


def simple_predictions(training, horizon):
    return {
        **predict_candidates(training, horizon),
        "naive": Baseline.fit("naive", training).forecast(horizon),
        **{method: predict(method, training, horizon) for method in EXTRA_METHODS},
    }


def evaluate_simple_fold(snapshot, scope, entities, fit, scoring, *, experiment_id):
    rows = fixed_origin_rows(
        snapshot, scope, entities, fit, scoring, simple_predictions, experiment_id=experiment_id
    )
    reference = rows[REFERENCE]
    return {
        method: {
            "comparison": compare(reference, rows[method]),
            "diagnostics": diagnostics(rows[method]),
        }
        for method in SIMPLE_METHODS
    }
