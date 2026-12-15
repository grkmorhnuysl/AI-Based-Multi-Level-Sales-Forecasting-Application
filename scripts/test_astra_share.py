import numpy as np
import pytest
from astra_share import budget, fit


def test_budget_constant_per_weekday():
    months = np.arange("2012-01", "2015-02", dtype="datetime64[M]").astype(
        "datetime64[D]"
    )
    days = np.busday_count(months[:-1], months[1:])
    history = days[:24] * 100.0
    expected = days[24:] * 100 * (1 + 0.5 * (days[12:24].sum() / days[:12].sum() - 1))
    np.testing.assert_allclose(budget(history), expected)
    with pytest.raises(ValueError):
        budget(history[:-1])


def test_share_cutoff_and_coverage():
    rng = np.random.default_rng(42)
    panel = rng.uniform(1, 100, (4, 50, 48))
    panel[:, 0, 24:28] = 0
    panel[:, 1, 24:27] = 0
    panel[:, 2, :36] = 0
    before = fit(panel, 36)
    assert list(before[0][:3]) == [False, True, False]
    panel[:, :, 36:] = 1e10
    after = fit(panel, 36)
    np.testing.assert_array_equal(before[0], after[0])
    np.testing.assert_array_equal(before[3], after[3])
    for name, val in before[1].items():
        assert val.shape == (48, 12)
        np.testing.assert_array_equal(val, after[1][name])
