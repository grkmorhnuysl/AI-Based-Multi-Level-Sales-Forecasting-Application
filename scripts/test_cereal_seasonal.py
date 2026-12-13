import numpy as np
import pandas as pd
from cereal_seasonal import (
    calendar,
    oracle_wape,
    predict,
    redistribute,
    shape,
    spike_adjustment,
)


def test_redistribution_preserves_total_and_zero_series():
    base = np.array([[5.0, 10.0], [0, 0]])
    out = redistribute(base, np.array([2.0, 0.5]))
    np.testing.assert_allclose(out.sum(1), base.sum(1))
    np.testing.assert_allclose(out[0], [10, 5])


def test_no_future_data_in_weekly_model():
    panel = np.random.default_rng(42).uniform(1, 50, (6, 20, 224))
    panel[1] = panel[0] * 0.2
    panel[4] = panel[2] * 0.6
    panel[5] = panel[4] * 0.5
    months = pd.period_range("1993-01", periods=12, freq="M")
    before = predict(panel, months)
    panel[:, :, calendar(224) >= months[0]] = np.nan
    after = predict(panel, months)
    assert len(before) == 7
    for name, values in before.items():
        assert np.isfinite(values).all() and (values >= 0).all()
        np.testing.assert_array_equal(values, after[name])


def test_no_calendar_signal_for_unknown_or_stable_history():
    dates = calendar(224)
    months = pd.period_range("1993-01", periods=6, freq="M")
    history = np.ones((6, 2, (dates < months[0]).sum()))
    history[:, 1, -80:] = np.nan
    for weights in shape(history, months):
        np.testing.assert_allclose(weights, 1)
    np.testing.assert_allclose(spike_adjustment(history), 1)


def test_oracle_ignores_missing_targets_but_counts_zero_predictions():
    a = np.array([[10.0, 20.0, np.nan], [20.0, 40.0, 10.0]])
    p = np.array([[5.0, 5.0, 50.0], [10.0, 10.0, 0.0]])
    assert oracle_wape(a, p, 0) == 10
    assert oracle_wape(a, p, 1) == 40
