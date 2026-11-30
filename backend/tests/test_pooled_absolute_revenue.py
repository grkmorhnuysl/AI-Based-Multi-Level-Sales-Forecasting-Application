import numpy as np

from app.model_series import Snapshot
from app.pooled_absolute_revenue import (
    direct_training_rows,
    monthly_matrix,
    pooled_forecasts,
    shared_season_forecast,
)


def test_rows_keep_zero_target_months_after_first_sale():
    panel = np.array([[0, 100, 100, 0, 300], [0, 0, 0, 500, 600]])
    features, labels, scales = direct_training_rows(panel)

    np.testing.assert_array_equal(labels, [0, 3, 3])
    np.testing.assert_array_equal(scales, [100, 100, 100])
    assert features[0, -1] < features[1, -1]


def test_pooled_forecasts_are_invariant_to_held_out_sales_and_new_series():
    months = tuple(f"2011-{month:02d}" for month in range(1, 8))
    fit = {"start": months[0], "end": months[5]}
    past = dict(zip(months[:6], [10000, 10000, 0, 20000, 0, 50000], strict=True))
    matrices = []
    for future in (10, 100000000):
        observations = {"P1": {**past, months[-1]: future}, "new": {months[-1]: future}}
        snapshot = Snapshot(frozenset(months), frozenset(), {"product": observations})
        entities, panel = monthly_matrix(snapshot, "product", fit)
        assert entities == ("P1",)
        matrices.append(panel)

    np.testing.assert_array_equal(*matrices)
    expected, expected_meta = pooled_forecasts(matrices[0], matrices[0], 12)
    actual, actual_meta = pooled_forecasts(matrices[1], matrices[1], 12)
    assert actual_meta == expected_meta
    for method in expected:
        assert actual[method].shape == (1, 12)
        np.testing.assert_array_equal(actual[method], expected[method])


def test_shared_season_uses_regular_series_for_the_calendar_effect():
    regular = np.array([[20] * 6 + [10] * 6, [60] * 6 + [30] * 6])
    sparse = np.array([[0] * 11 + [1000000]])
    forecast = shared_season_forecast(np.concatenate((regular, sparse)), 12)
    np.testing.assert_allclose(forecast[:2], shared_season_forecast(regular, 12))
    assert forecast[0, 0] > forecast[0, -1] > 0
    assert (forecast[-1] == 0).all()
