import numpy as np
import pandas as pd
from astra_family import design, fit, peers


def test_no_self_or_empty_peer():
    amounts = np.repeat(np.array([[10.0], [20.0], [50.0], [30.0]]), 12, axis=1)
    totals = peers(amounts, np.array(["AA", "AA", "", ""]))[0]
    np.testing.assert_allclose(np.expm1(totals[:, 0]), [20, 10, 0, 0])


def test_family_cutoff():
    rng = np.random.default_rng(5)
    panel = rng.integers(1, 20, (4, 32, 48)).astype(float)
    panel[:, 16:, :20] = 0
    ids = np.array([str(i) for i in range(32)])
    labels = pd.DataFrame(
        [
            (k, m, "NAME " + str(int(k) % 4), "750", "12")
            for k in ids
            for m in range(48)
        ],
        columns=["item_no", "month", "im_desc", "bottle_volume_ml", "pack"],
    )
    before = design(panel, ids, labels, 12)
    assert before[0].sum() == 16
    assert design(panel, ids, labels, 21)[0].sum() == 32
    a = fit(panel, ids, labels, 36)
    assert a[0].sum() == 16
    panel[:, :, 36:] = 999
    labels.loc[labels.month >= 36, ["im_desc", "pack"]] = ["GIFT NEW", "99"]
    b = fit(panel, ids, labels, 36)
    np.testing.assert_array_equal(a[0], b[0])
    for name, p in a[1].items():
        np.testing.assert_array_equal(p, b[1][name])
        assert p.shape == (16, 12)
    panel[:, :, 12:] = 0
    labels.loc[labels.month >= 12, "im_desc"] = "SOOH"
    np.testing.assert_array_equal(before[1], design(panel, ids, labels, 12)[1])
