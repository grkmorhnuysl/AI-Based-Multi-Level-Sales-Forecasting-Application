import numpy as np

from app.activity_regime_revenue import monthly_count_median, regime_candidates
from app.renewal_revenue import month_start


def test_calendar_overlap_counts_follow_the_transition_orientation():
    # With deterministic switching, only the three days in week two can have sales.
    rates = np.array([[0.0, 1.0]])
    transitions = np.array([[0.0, 1.0], [1.0, 0.0]])
    states = np.array([[[1.0, 0.0]], [[0.0, 1.0]]])

    np.testing.assert_array_equal(monthly_count_median(rates, transitions, states, 5, 10), [3])


def test_activity_regimes_do_not_use_target_sales_and_preserve_reconciled_totals():
    start = month_start("2009-12")
    origin = month_start("2010-12")
    cutoff = (origin - start).days
    panel = np.zeros((3, cutoff + 62), dtype=np.int64)
    panel[0, : cutoff - 50 : 3] = 100000
    panel[1, :cutoff:10] = 90000
    panel[2, cutoff - 90 : cutoff : 6] = 200000
    mutated = panel.copy()
    mutated[:, cutoff:] = 1000000000
    months = ("2010-12", "2011-01")
    reference = np.array([[100.0, 300.0, 150.0], [300.0, 500.0, 150.0]])

    expected = regime_candidates(panel, start, months, reference)
    actual = regime_candidates(mutated, start, months, reference)

    for name, values in actual.items():
        np.testing.assert_array_equal(values, expected[name])
        assert (values >= 0).all()
        if name.startswith("regime_reference_"):
            np.testing.assert_allclose(values.sum(axis=1), reference.sum(axis=1))
