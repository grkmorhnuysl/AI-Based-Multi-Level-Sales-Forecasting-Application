import numpy as np

from app.renewal_revenue import month_start
from app.weekly_factor_revenue import closed_weeks, factor_candidates, to_monthly


def test_weekly_inputs_omit_incomplete_start_week_and_every_future_day():
    daily = np.ones((2, 190), dtype=np.int64) * 10000
    daily[:, :4] = 5000000
    daily[:, 186:] = 9000000

    np.testing.assert_array_equal(closed_weeks(daily, 186), np.full((2, 26), 7))


def test_month_split_keeps_exact_days_at_week_boundaries():
    weeks = np.array([[70, 140]])

    np.testing.assert_array_equal(to_monthly(weeks, [0, 8, 10]), [[90], [40]])


def test_overwritten_future_does_not_change_factors_or_reference_totals():
    start = month_start("2010-01")
    first = month_start("2011-01")
    cutoff = (first - start).days
    daily = np.zeros((2, cutoff + 60), dtype=np.int64)
    daily[0, :cutoff:3] = 100000
    daily[1, :cutoff:5] = 200000
    altered = daily.copy()
    altered[:, cutoff:] = 999999999
    reference = np.array([[100.0, 200.0], [50.0, 130.0]])

    expected = factor_candidates(daily, start, ("2011-01", "2011-02"), reference)
    actual = factor_candidates(altered, start, ("2011-01", "2011-02"), reference)

    for name, values in actual.items():
        np.testing.assert_array_equal(values, expected[name])
        assert (values >= 0).all()
        if name.endswith(("_distribution_blend", "_relative_change")):
            np.testing.assert_allclose(values.sum(axis=1), reference.sum(axis=1))
    np.testing.assert_allclose(
        actual["factor_4_level_blend"], 0.75 * actual["factor_4_direct"] + 0.25 * reference
    )
