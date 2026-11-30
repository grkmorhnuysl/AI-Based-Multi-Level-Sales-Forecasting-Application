import numpy as np

from app.renewal_revenue import forecast_candidates, gap_hazard, month_start, project_events


def test_unfinished_gap_adds_exposure_without_creating_an_event():
    rate, hazards = gap_hazard(np.array([3, 3]), 0)
    censored_rate, censored_hazards = gap_hazard(np.array([3, 3]), 3)

    assert rate == 2 / 6
    assert censored_rate == 2 / 9
    assert censored_hazards[2] < hazards[2]
    assert censored_hazards[2] > censored_hazards[1]


def test_gap_duration_refreshes_after_each_projected_purchase():
    hazards = np.array([[0.0, 1.0, 1.0], [0.25, 0.25, 0.25]])
    probabilities = project_events(hazards, np.array([1, 30]), 5)

    np.testing.assert_array_equal(probabilities[0], [1, 0, 1, 0, 1])
    np.testing.assert_allclose(probabilities[1], 0.25)


def test_future_sales_do_not_change_renewal_forecasts_or_reference_totals():
    start = month_start("2020-01")
    target = month_start("2020-04")
    cutoff = (target - start).days
    history = np.zeros((2, cutoff + 61), dtype=np.int64)
    history[0, :cutoff:3] = 100000
    history[1, :cutoff:7] = 70000
    changed = history.copy()
    changed[:, cutoff:] = 200000000
    reference = np.array([[100, 600], [120, 600]])
    months = ("2020-04", "2020-05")

    original = forecast_candidates(history, start, months, reference)
    alternative = forecast_candidates(changed, start, months, reference)

    for method in original:
        np.testing.assert_array_equal(original[method], alternative[method])
        assert np.isfinite(original[method]).all()
        if method != "renewal_level":
            np.testing.assert_allclose(original[method].sum(axis=1), reference.sum(axis=1))
