from collections import Counter

import numpy as np
import pytest
from astra_gbp_bound import hull_error
from astra_mmo import forecast
from astra_mmo_data import read_part
from astra_mmo_lock import read_validation
from astra_variance import blend, fit


def test_holdout_unparsed(tmp_path):
    file = tmp_path / "test.csv"
    head = (
        "Year,Month,a,b,c,d,e,f,Species Code,g,h,Landed Weight (tonnes),Value (£) (a)\n"
    )
    body = "".join(
        f"{year},{month},1,2,3,4,5,6,COD,7,8,1,{val}\n"
        for year, val in [(2023, "2"), (2024, "3"), (2025, "DO_NOT_PARSE")]
        for month in range(1, 13)
    )
    file.write_text(head + body + "END OF DATA,,,,\n", encoding="utf-8")
    totals = {}
    assert read_part(file, 2023, 2025, totals, Counter()) == 36
    assert len(totals) == 12 and all(k[0].startswith("2023") for k in totals)
    assert sum(read_validation(file).values()) == 36
    file.write_text(
        head + body.replace("2024,1,", "2023,1,") + "END OF DATA,,,,\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        read_validation(file)
    with pytest.raises(ValueError):
        read_part(file, 2023, 2025, {}, Counter())


def test_mmo_cutoff(tmp_path):
    a = np.random.default_rng(42).uniform(1, 10, (3, 30, 60))
    a[:, 0, :12] = 0
    m, p = forecast(a, 48, tmp_path)
    a[:, :, 48:] = np.nan
    n, q = forecast(a, 48, tmp_path)
    assert not m[0]
    np.testing.assert_array_equal(m, n)
    for k in p:
        np.testing.assert_array_equal(p[k], q[k])


def test_oof_purge():
    y = np.ones((3, 12))
    x = np.stack([y * 2, y, y * 3], axis=2)
    r = np.arange(3) / 2
    records = {36: (x, r, y), 39: (x, r, y * np.nan)}
    w, ends, status = fit(records, 48, True)
    assert ends == [36] and status == "fit"
    np.testing.assert_allclose(blend(x, r, w), y, atol=1e-5)
    with pytest.raises(ValueError):
        fit(records, 47, True)


def test_hull():
    y = np.array([0.0, 4.0, 10.0])
    np.testing.assert_array_equal(hull_error(y, [np.ones(3), np.full(3, 6)]), [1, 0, 4])


def test_analog_currency_and_quantile():
    from astra_analog import analog, scale_gbp

    company = np.array([6.0] + [3.0] * 11)
    scale = scale_gbp(np.array([10000.0, 20000.0]), company, 1)
    np.testing.assert_allclose(scale, [2.0, 4.0])
    x = np.arange(4.0)[:, None]
    # Two neighbours per query, GBP grids [0,2] and [4,12].
    out = analog(x, np.array([0.0, 1.0, 1.0, 3.0]), x[[0, 3]], scale, 9.0)
    np.testing.assert_allclose(out, [1.0, 8.0])


def test_analog_future_invariance(monkeypatch):
    import astra_analog as model
    import pandas as pd

    def fake_issue(events, values, company, *args):
        return values.index, {"calendar": values.to_numpy(float)}

    def fake_state(events, table, t):
        s = table.iloc[:, t - 4 : t].mean(axis=1).to_numpy()
        return np.tile(s[:, None], (1, 16)), s

    monkeypatch.setattr(model, "issue", fake_issue)
    monkeypatch.setattr(model, "state", fake_state)
    data = pd.DataFrame(
        {
            "product_id": np.repeat(np.arange(10), 24),
            "month": np.tile(np.arange(24), 10),
            "customer_id": 1,
            "units": np.arange(1, 241) * 10000,
        }
    )
    before = model.forecast(data)[2]
    data.loc[data.month >= 12, "units"] = 99999999
    after = model.forecast(data)[2]
    for key in before:
        np.testing.assert_array_equal(before[key], after[key])
