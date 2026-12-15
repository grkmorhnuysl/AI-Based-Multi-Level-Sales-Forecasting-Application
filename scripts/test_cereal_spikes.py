import numpy as np
import pandas as pd
from cereal_spikes import calendar, diagnose, predict


def test_future_campaigns_never_change_forecasts():
    panel = np.random.default_rng(7).uniform(1, 80, (6, 32, 224))
    panel[1] = panel[0] * 0.1
    panel[4] = panel[2] * 0.8
    panel[5] = panel[4] * 0.9
    months = pd.period_range("1993-01", periods=12, freq="M")
    before, prob, prior, level = predict(panel, months)
    panel[:, :, calendar(224) >= months[0]] = np.nan
    after, new_prob, new_prior, new_level = predict(panel, months)
    np.testing.assert_array_equal(prob, new_prob)
    np.testing.assert_array_equal(level, new_level)
    assert prior == new_prior and np.all((prob >= 0) & (prob <= 1))
    for name, values in before.items():
        np.testing.assert_array_equal(values, after[name])
    np.testing.assert_allclose(before["share"].sum(0), before["middle"].sum(0))
    assert np.all(before["risk"] <= 1.2 * before["middle"] + 1e-8)


def test_overlap_and_missing_observations():
    actual = np.array([20.0, 10.0, 0.0, np.nan, 50.0])
    result = diagnose(
        actual,
        np.array([5.0, 5.0, 0.0, 0.0, 0.0]),
        np.array([10.0, 10.0, 10.0, 10.0, 0.0]),
        np.array([1.0, 0.0, 0.0, 0.0, 0.0]),
        0.5,
        np.full(5, 10.0),
    )
    assert result["n"] == 3
    assert result["joint_error"] == 50
    assert result["spike_shortfall"] == 100
    assert result["brier"] == 0 and result["constant_brier"] == 0.25
