import numpy as np
from scipy.sparse import csr_matrix

from app.baselines import future_months
from app.counterpart_revenue import SPEND_PRIOR, CounterpartAdjustment, linked_change
from app.renewal_revenue import month_start


def test_focal_link_is_excluded_from_counterpart_growth():
    earlier = csr_matrix([[1000000, 1500000, 0]])
    recent = csr_matrix([[9000000, 3000000, 0]])

    change = linked_change(earlier + recent, recent, earlier)

    np.testing.assert_allclose(change[0], (3000000 + SPEND_PRIOR) / (1500000 + SPEND_PRIOR))
    assert change[1] == 2.5
    assert change[2] == 1


def test_future_rows_cannot_change_adjustments_and_preserved_totals():
    years = ("2010-01", *future_months("2010-01", 13))
    old = csr_matrix([[10000, 2500000], [880000, 100000]])
    new = csr_matrix([[1000000, 2500000], [900000, 200000]])
    observed = [old] * 9 + [new] * 3
    start = month_start(years[0])
    boundary = (month_start(years[12]) - start).days
    panel = np.full((2, boundary + 90), 500000, dtype=np.int64)
    changed_panel = panel.copy()
    changed_panel[:, boundary:] = 90000000
    reference = np.array([[150, 250], [170, 270]])
    periods = years[12:]

    expected = CounterpartAdjustment(observed + [old, old], years, [0, 1])(
        panel, start, periods, reference
    )
    actual = CounterpartAdjustment(observed + [new, new], years, [0, 1])(
        changed_panel, start, periods, reference
    )

    for name in expected:
        np.testing.assert_array_equal(expected[name], actual[name])
        if name.endswith("preserve_total"):
            np.testing.assert_allclose(actual[name].sum(axis=1), reference.sum(axis=1))
