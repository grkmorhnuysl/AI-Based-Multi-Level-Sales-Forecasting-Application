import numpy as np

from app.renewal_revenue import month_start
from app.sale_day_value_research import SaleDayValueForecast, mark_features, training_marks


def test_training_targets_use_value_per_active_day_in_closed_window():
    history = np.zeros((2, 112))
    history[:, :84:3] = 10
    history[0, 84] = 20
    history[0, 90] = 30
    _, scale = mark_features(history[:, :84])

    inputs, targets, weights, max_lead = training_marks(history)

    assert inputs.shape[0] == 1
    np.testing.assert_allclose(targets, [25 / scale[0]])
    np.testing.assert_allclose(weights, [np.sqrt(2 * scale[0])])
    assert max_lead == 0


def test_future_activity_and_high_value_orders_do_not_change_amount_prediction():
    start = month_start("2020-01")
    cutoff = (month_start("2020-05") - start).days
    series = np.zeros((2, cutoff + 61), dtype=np.int64)
    series[0, :cutoff:4] = 50000
    series[1, :cutoff:7] = 60000
    changed = series.copy()
    changed[:, cutoff:] = 5000000
    reference = np.array([[100.0, 150.0], [120.0, 180.0]])

    def predict(panel):
        return SaleDayValueForecast()(panel, start, ("2020-05", "2020-06"), reference)

    former, latter = predict(series), predict(changed)
    for name in former:
        np.testing.assert_array_equal(latter[name], former[name])
        assert (latter[name] >= 0).all()
    np.testing.assert_allclose(
        latter["relative_gamma_value_preserve_total"].sum(axis=1), reference.sum(axis=1)
    )
