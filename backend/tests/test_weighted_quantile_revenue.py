import numpy as np

from app.renewal_revenue import month_start
from app.weekly_factor_revenue import factor_candidates
from app.weighted_quantile_revenue import closed_features, direct_rows, quantile_candidates


def test_direct_labels_cover_closed_months_and_keep_gbp_weights_at_each_lead():
    panel = np.tile(np.arange(1, 6), 30).reshape(30, 5).T.reshape(1, 150)
    boundaries = np.arange(0, 151, 30)

    rows, labels, weights = direct_rows(panel, boundaries)
    _, scale = closed_features(panel[:, :90])

    np.testing.assert_allclose(rows[:, -2], np.log1p([1, 2, 1]))
    np.testing.assert_allclose(labels[:2] * scale, [120, 150])
    np.testing.assert_allclose(weights[:2] / scale, [1, 1 / np.sqrt(2)])
    np.testing.assert_array_equal(rows[:, -1], 1)


def test_changing_all_future_sales_preserves_fitted_quantiles_and_blends():
    start = month_start("2009-12")
    first = month_start("2010-12")
    cutoff = (first - start).days
    panel = np.zeros((3, cutoff + 62), dtype=np.int64)
    panel[0, :cutoff:7] = 30000
    panel[1, :cutoff:12] = 70000
    panel[2, :cutoff:26] = 130000
    future = panel.copy()
    future[:, cutoff:] = 100000000
    reference = np.full((2, 3), 60)
    months = ("2010-12", "2011-01")

    expected = quantile_candidates(panel, start, months, reference)
    changed = quantile_candidates(future, start, months, reference)

    for method in expected:
        np.testing.assert_array_equal(changed[method], expected[method])
        assert changed[method].shape == (2, 3)
        assert (changed[method] >= 0).all()
    assert (changed["gbp_weighted_q65"] >= changed["gbp_weighted_median"]).all()
    np.testing.assert_allclose(
        changed["gbp_weighted_median_with_reference"],
        0.75 * changed["gbp_weighted_median"] + 0.25 * reference,
    )
    np.testing.assert_allclose(
        changed["gbp_median_keep_reference_total"].sum(axis=1), reference.sum(axis=1)
    )
    seasonal = factor_candidates(panel, start, months, reference)["local_seasonal_direct"]
    np.testing.assert_allclose(
        changed["gbp_median_keep_weekly_season_total"].sum(axis=1), seasonal.sum(axis=1)
    )
