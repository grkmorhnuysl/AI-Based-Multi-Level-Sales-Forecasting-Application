import numpy as np
import pandas as pd
from astra_phase36 import calendar, forecast, phases, siblings
from astra_phase36_report import score


def test_sibling_ignores_own_absent_other():
    x = np.array([[1, 2, 3], [4, 5, np.nan], [7, 8, 9]], float)
    y = siblings(x, np.array([100001, 100002, 200001]))
    np.testing.assert_allclose(y[0], x[1])
    np.testing.assert_allclose(y[1], x[0])
    assert np.isnan(y[2]).all()


def test_week_phase_preserves_gaps():
    a = np.zeros((8, 2, 52))
    a[6, :, ::4] = 1
    a[6, :, 4] = np.nan
    x, other = phases(a, np.array([100001, 100002]), np.ones(2), [1, 3])
    np.testing.assert_array_equal(x[:, 0, 0], [1, 0])
    np.testing.assert_array_equal(other[:, 0, 0], [1, 0])


def test_full_future_changes_do_not_affect_predictions():
    rng = np.random.default_rng(42)
    months = pd.period_range("1991-01", periods=12, freq="M")
    data = rng.uniform(1, 5, (8, 32, 140))
    data[0] = rng.lognormal(4, 1.3, (32, 140))
    data[6] = rng.binomial(1, 0.2, (32, 140))
    ids = np.arange(32) + 100000
    mask = np.ones(32, dtype=bool)
    a = forecast(data, ids, mask, months, {})
    data[:, :, calendar(140) >= months[0]] = np.nan
    b = forecast(data, ids, mask, months, {})
    for k in a:
        np.testing.assert_array_equal(a[k], b[k])


def test_score_separates_unknown_from_zero():
    y = np.array([[np.nan, 0.0, 10.0, 2.0]])
    result = score(
        y, np.ones_like(y), np.array([[1, 1, 2, 0]]), np.array([[1, 0.3, 0.9, 0.1]])
    )
    assert result["n"] == 3 and result["valid_all"] == 2
    assert result["ae"] == 11 and result["hits_all"] == 1
    np.testing.assert_allclose(result["brier_all"], 0.1)


def test_alert_exact_expectation():
    from astra_alert37 import terms

    y = np.array([0.0, 10.0, np.nan, 0.0])
    p = np.ones(4)
    size = p * 9
    threshold = np.array([2.0, 2.0, 2.0, 0.0])
    base, hit, false = terms(y, p, size, threshold)
    np.testing.assert_array_equal(base, [11, -7, 83])
    np.testing.assert_array_equal(hit, [-8, 8, -80])
    np.testing.assert_array_equal(false, [8, 8, 80])


def test_roc_tied_probabilities():
    from astra_size38_report import recall_at

    y = np.array([True, False, True, False])
    p = np.array([0.7, 0.7, 0.9, 0.1])
    assert recall_at(y, p, 0.01) == 1
    assert recall_at(y, p, 0.5) == 2


def test_size_history_only():
    from astra_size38 import amount

    rng = np.random.default_rng(42)
    months = pd.period_range("1991-01", periods=12, freq="M")
    data = rng.uniform(1, 5, (8, 32, 140))
    data[0] = rng.lognormal(4, 1.3, (32, 140))
    data[6] = rng.binomial(1, 0.2, (32, 140))
    ids = np.arange(32) + 100000
    mask = np.ones(32, dtype=bool)
    prob = rng.random((32, 12))
    a = amount(data, ids, mask, months, {}, prob)
    data[:, :, calendar(140) >= months[0]] = 1e8
    b = amount(data, ids, mask, months, {}, prob)
    for k in a:
        np.testing.assert_array_equal(a[k], b[k])


def test_cost_policy_can_act_and_ignores_unclosed_paths():
    from astra_cost39 import decide

    m = pd.Period("1993-01", freq="M")
    p = np.ones((40, 12))
    inputs = (p, p * 3, p * 0.5, p * 2)
    issued = {m - 12: inputs, m - 11: inputs, m: inputs}
    pred, n = decide(m, issued, {m - 12: p * 3})
    assert n == 1
    np.testing.assert_array_equal(pred, p * 3)
    revised, n = decide(m, issued, {m - 12: p * 3, m - 11: p, m: p})
    np.testing.assert_array_equal(revised, pred)
    cold, n = decide(m, {m: inputs, m - 11: inputs}, {})
    assert n == 0
    np.testing.assert_array_equal(cold, p)
