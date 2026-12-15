import numpy as np
import pandas as pd
import pytest
from astra_days import BASE, estimate, labels


def test_known_holiday_rules():
    days = pd.date_range("2019-01-01", "2019-12-31")
    assert list(days[labels(days, True) == 7].strftime("%m-%d")) == [
        "01-01",
        "05-27",
        "07-04",
        "09-02",
        "11-28",
        "12-25",
    ]
    assert (labels(days, False) < 7).all()


@pytest.mark.parametrize("cut", [63, 72, 96])
def test_calendar_forecast_only_uses_past(cut):
    dates = pd.date_range(BASE, periods=cut + 13, freq="MS")
    daily = np.ones((dates[-1] - BASE).days)
    totals = np.diff(dates[: cut + 1].to_numpy(dtype="datetime64[D]")).astype(float)
    for holiday in (False, True):
        result, w = estimate(totals, daily, holiday)
        np.testing.assert_allclose(w, 1)
        daily[(dates[cut] - BASE).days :] = np.nan
        np.testing.assert_array_equal(result, estimate(totals, daily, holiday)[0])
    daily[(dates[cut - 1] - BASE).days : (dates[cut] - BASE).days] = 0
    with pytest.raises(ValueError, match="Missing month"):
        estimate(totals, daily, True)
