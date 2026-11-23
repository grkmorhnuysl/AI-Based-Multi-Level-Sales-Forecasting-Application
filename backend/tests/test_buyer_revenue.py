import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("xgboost")


def test_origin_features_ignore_future_sales_and_orders():
    from app.buyer_revenue import features

    history = np.arange(1, 21, dtype=float)
    signals = np.arange(60, dtype=float).reshape(20, 3)
    expected, scale = features(history, signals, 14, 3, "2011-05")
    history[15:] = 1e9
    signals[15:] = 1e9
    actual, new_scale = features(history, signals, 14, 3, "2011-05")
    assert scale == new_scale
    np.testing.assert_equal(actual, expected)


def test_weekly_windows_do_not_train_on_forecast_month():
    from datetime import date

    from app.weekly_windows import WeeklyWindows

    start = date(2010, 1, 1).toordinal()
    boundary = date(2010, 7, 1).toordinal()
    days = list(range(start, boundary + 20, 3))
    amounts = np.arange(len(days)) + 1
    updated = np.where(np.asarray(days) >= boundary, amounts * 1000, amounts)

    def predict(values):
        daily = {"item": (days, [0, *np.cumsum(values)])}
        windows = WeeklyWindows(daily, ["item"], "2010-01", "2010-08")
        return windows.predict("2010-07", 31)

    np.testing.assert_equal(predict(amounts), predict(updated))
