import numpy as np
from astra_recurrence import features, fit
from astra_share import fit as original
from astra_share_check import replay


def test_recurrence_respects_product_exposure():
    h = np.ones((4, 4, 60))
    h[:, 1, :48] = 0
    h[:, 2, 48:52] = 0
    h[0, 0, ::12] = 10
    use, x, _, _ = features(h)
    assert use.tolist() == [True, True, False, True]
    assert (x[0, :, -3] == 5).all()
    assert (x[1, :, -3] == 1).all()
    assert x[0, 0, -4] == 1 and x[0, 1, -4] == 0


def test_recurrence_and_replay_are_fixed_origin(tmp_path):
    rng = np.random.default_rng(42)
    panel = rng.uniform(1, 100, (4, 48, 48))
    panel[:, 0, :36] = 0
    a, p, _ = fit(panel, 36)
    b, q, _, _ = replay(panel[:, :, :36], 2015, tmp_path)
    np.testing.assert_array_equal(a, b)
    np.testing.assert_allclose(q["share_mean"], original(panel, 36)[1]["share_mean"])
    panel[:, :, 36:] = 1e9
    c, r, _ = fit(panel, 36)
    np.testing.assert_array_equal(a, c)
    for k in p:
        np.testing.assert_array_equal(p[k], r[k])
