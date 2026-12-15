import astra_iowa as ia
import astra_mix as mix
import numpy as np
import pandas as pd


def test_iowa_future_and_closed_labels():
    panel = np.random.default_rng(42).gamma(2, 10, (3, 35, 60))
    panel[:, 0, :24] = 0
    panel[0, 1, 0] = np.nan
    mask = ia.cohort(panel[0])
    assert not mask[:2].any()
    a, _ = ia.forecast(panel[:, mask], 24)
    panel[:, :, 24:] = np.nan
    np.testing.assert_array_equal(mask, ia.cohort(panel[0]))
    b, _ = ia.forecast(panel[:, mask], 24)
    for key in a:
        np.testing.assert_array_equal(a[key], b[key])
        assert a[key].shape == (33, 12)


def test_mix_future():
    rng = np.random.default_rng(11)
    panel = rng.gamma(2, 10, (6, 20, 180))
    panel[1] = panel[0] * (rng.random(panel[0].shape) < 0.15)
    start = pd.Period("1992-01")
    a = mix.predict(panel, start)
    panel[:, :, mix.calendar(180) >= start] = np.nan
    b = mix.predict(panel, start)
    for key in a:
        np.testing.assert_array_equal(a[key], b[key])


def test_oof_cannot_read_current_actual_or_future_columns():
    from astra_oof import predict

    rng = np.random.default_rng(25)

    def snapshot():
        past = rng.uniform(1, 100, (60, 24))
        past[:15, -10:] = 0
        return {
            "past": past,
            "actual": rng.random((60, 12)) * 100,
            "store50": rng.random((60, 12)) * 100,
            "seasonal": past[:, -12:],
        }

    archive = [snapshot(), snapshot()]
    now = snapshot()
    before = predict(archive, now)
    now["actual"][:] = np.nan
    after = predict(archive, now)
    for key in ("local", "global"):
        np.testing.assert_array_equal(before[0][key], after[0][key])
        assert (after[0][key] >= 0).all()
    for i in (1, 2):
        np.testing.assert_array_equal(before[i], after[i])
