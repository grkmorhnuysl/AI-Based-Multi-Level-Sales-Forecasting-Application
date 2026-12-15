import numpy as np
import pytest
from astra_quantity import forecast, design


def test_quantity_fixed_origin(tmp_path):
    rng = np.random.default_rng(42)
    panel = rng.uniform(1, 50, (4, 60, 48))
    panel[:, 0, :36] = 0
    panel[:, 1, 33:36] = 0
    a = forecast(panel, 36, tmp_path / "first.ubj")
    panel[:, :, 36:] = np.nan
    b = forecast(panel, 36, tmp_path / "second.ubj")
    for x, y in zip(a[:-1], b[:-1], strict=True):
        np.testing.assert_array_equal(x, y)
    assert not a[0][0] and a[0][1]
    assert a[1].shape == (59, 12)
    np.testing.assert_allclose(
        a[2][0], panel[0, 1, 24:36].sum() / panel[2, 1, 24:36].sum()
    )


def test_missing_units_not_zero():
    panel = np.ones((4, 4, 36))
    panel[2, 0, -1] = np.nan
    with pytest.raises(ValueError, match="Incomplete volume"):
        design(panel)


def test_price_relative_and_scale():
    panel = np.ones((4, 4, 36))
    panel[0, 0, -1] = 2
    m, x, w, level, p = design(panel)
    assert m.all()
    np.testing.assert_allclose(p[0], 4 / 3)
    np.testing.assert_allclose(x[0, -1, -2], 24 / 13)
    np.testing.assert_allclose(level, 0.25)


def test_quarterly_schedules_exclude_future(tmp_path):
    from astra_phase import fit_schedule

    panel = np.random.default_rng(22).uniform(1, 50, (4, 40, 48))
    a = forecast(panel, 36, tmp_path / "base.ubj")
    for j in range(3):
        m, p, _ = fit_schedule(panel, 36, j, tmp_path / f"{j}.ubj")
        if j == 0:
            np.testing.assert_array_equal(a[0], m)
            np.testing.assert_array_equal(a[1], p)
        altered = panel.copy()
        altered[:, :, 36:] = np.nan
        _, q, _ = fit_schedule(altered, 36, j, tmp_path / f"{j}-check.ubj")
        np.testing.assert_array_equal(p, q)
    with pytest.raises(ValueError):
        fit_schedule(panel, 36, 3, tmp_path / "invalid.ubj")
