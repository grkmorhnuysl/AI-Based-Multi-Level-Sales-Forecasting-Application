import numpy as np
import pandas as pd
from astra_timing import forecast, mixture, peer_signals
from astra_timing_diagnostics import reallocate


def test_mixed_quantile():
    p = np.array([0, 0.5, 0.5 / 0.9, 0.5 / 0.7, 1])
    np.testing.assert_allclose(mixture(p, np.tile([3, 1, 2], (5, 1))), [0, 0, 1, 2, 3])


def test_own_sales_excluded_and_unknown_neutral():
    cash = np.arange(4 * 24, dtype=float).reshape(4, 2, 12)
    keys = np.array(["a", "a", "", ""])
    before = np.stack(peer_signals(cash, keys))
    cash[0] *= 30
    after = np.stack(peer_signals(cash, keys))
    np.testing.assert_allclose(before[:, 0], after[:, 0])
    np.testing.assert_array_equal(after[:2, 2:], np.ones((2, 2, 12)))
    assert not after[2, 2:].any()


def test_reallocation_zero_profile():
    reference = np.array([[1, 2], [0, 0], [3, 3]], float)
    p = np.array([[0, 0], [1, 1], [1, 2]], float)
    np.testing.assert_array_equal(reallocate(p, reference), [[1, 2], [0, 0], [2, 4]])


def test_future_transactions_and_labels_cannot_change_results():
    rng = np.random.default_rng(410)
    panel = rng.uniform(1, 50, (4, 45, 36))
    panel[0] *= rng.random((45, 36)) > 0.4
    ids = np.arange(45).astype(str)
    labels = pd.DataFrame(
        {
            "item_no": np.tile(ids, 2),
            "category_code": "1",
            "vendor_number": "4",
            "month": np.repeat([0, 24], len(ids)),
        }
    )
    before, aux = forecast(panel, ids, 24, labels)
    panel[:, :, 24:] = np.nan
    labels.loc[labels.month >= 24, "category_code"] = ids
    labels.loc[labels.month >= 24, "vendor_number"] = ids
    after, aux2 = forecast(panel, ids, 24, labels)
    for k in before:
        np.testing.assert_array_equal(before[k], after[k])
        assert before[k].shape == (45, 12)
    for k in ("prob", "prior", "freq"):
        np.testing.assert_array_equal(aux[k], aux2[k])
