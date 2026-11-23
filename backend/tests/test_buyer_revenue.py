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
        return np.stack(
            [
                windows.predict("2010-07", 31),
                windows.predict("2010-07", 31, relative=True),
                windows.recent_weekly_level("2010-07", 31),
            ]
        )

    np.testing.assert_equal(predict(amounts), predict(updated))


def test_seasonal_adjustments_use_relative_shares_and_preserve_cohort_total():
    from app.buyer_revenue import family_seasonality, seasonal_shares

    history = np.array([[8, 8] + [2] * 10, [2, 2] + [8] * 10])
    baseline = np.array([[100], [100]])
    for forecast in (
        seasonal_shares(history, baseline, 4),
        family_seasonality(history, baseline, np.array([0, 1])),
    ):
        assert forecast.shape == baseline.shape
        assert forecast[0, 0] > 100 > forecast[1, 0]
        assert abs(forecast.sum() - baseline.sum()) <= 1

    shared_family = family_seasonality(history, baseline, np.array([0, 0]))
    np.testing.assert_equal(shared_family, baseline)


def test_quantity_forecast_preserves_zero_sales_and_returns_revenue_units():
    from app.buyer_revenue import quantity_revenue

    units = np.tile([[0], [4], [4]], (1, 12))
    money = units * np.array([[10000], [10000], [20000]])
    predictions = quantity_revenue(money, units).ravel()
    assert predictions[0] == 0
    np.testing.assert_allclose(predictions[1:], [40000, 80000], atol=100)  # one penny


def test_invoice_components_group_lines_and_use_only_previous_months(tmp_path):
    from app.invoice_components import invoice_components

    path = tmp_path / "orders.csv"
    header = "sale_date,product_id,invoice_no,revenue\n"
    rows = [
        "2010-01-02,p,i1,5.00",
        "2010-01-02,p,i1,5.00",
        "2010-02-03,p,i2,30.00",
        "2010-02-05,p,i3,8.00",
        "2010-03-01,p,i4,1000.00",
    ]
    path.write_text(header + "\n".join(reversed(rows)), encoding="utf-8")
    months = ["2010-01", "2010-02", "2010-03"]
    parts = invoice_components(path, ["p"], months)
    np.testing.assert_equal(parts[0, 0], [100000, 0, 1, 0])
    np.testing.assert_equal(parts[0, 1], [180000, 200000, 2, 1])
    path.write_text(header + "\n".join(rows[:-1]), encoding="utf-8")
    np.testing.assert_equal(invoice_components(path, ["p"], months)[:, :2], parts[:, :2])


def test_buyer_recurrence_excludes_anonymous_orders_and_later_months(tmp_path):
    from app.invoice_components import basket_forecast, buyer_baskets, repeat_buyer_signals

    path = tmp_path / "baskets.csv"
    path.write_text(
        "sale_date,customer_id,product_id,revenue\n"
        "2010-01-02,,p,8.00\n2010-01-03,a,p,2.00\n"
        "2010-02-01,,p,10.00\n2010-02-02,a,p,5.00\n2010-02-03,b,p,5.00\n",
        encoding="utf-8",
    )
    baskets = buyer_baskets(path, ["p"], ["2010-01", "2010-02", "2010-03"])
    features = repeat_buyer_signals(baskets)
    np.testing.assert_allclose(features[0, 1], [0.25, 0.5, np.log(2)])
    np.testing.assert_equal(features[:, :2], repeat_buyer_signals(baskets[:2]))
    assert basket_forecast(baskets + baskets).shape == (1, 1)


def test_catalog_neighbors_use_only_names_known_at_cutoff(tmp_path):
    from app.catalog_revenue import catalog_adjustment, catalog_neighbors

    path = tmp_path / "catalog.csv"
    path.write_text(
        "sale_date,product_id,description\n2010-01-01,a,Christmas lights\n"
        "2010-01-01,b,Christmas lights\n2010-01-01,c,Tea mug\n"
        "2010-02-01,c,Christmas lights\n2010-02-02,c,Christmas lights\n",
        encoding="utf-8",
    )
    neighbors = catalog_neighbors(path, ["a", "b", "c"], "2010-01")
    np.testing.assert_equal(neighbors.toarray(), [[0, 1, 0], [1, 0, 0], [0, 0, 0]])
    baseline = np.ones((3, 1)) * 100
    history = np.ones((3, 12))
    np.testing.assert_equal(catalog_adjustment(history, baseline, neighbors), baseline)


def test_weekday_exposure_uses_only_completed_days():
    from datetime import date

    from app.weekly_windows import WeeklyWindows

    origin = date(2011, 5, 1).toordinal()
    offsets = list(range(origin - 84, origin, 7))
    daily = {"a": (offsets + [origin], [0, *np.cumsum([10] * 12 + [10000])])}
    windows = WeeklyWindows(daily, ["a"], "2011-01", "2011-06")
    np.testing.assert_allclose(windows.weekday_mix("2011-05", 28), [[1]])
    np.testing.assert_allclose(windows.weekday_mix("2011-05", 31), [[5 / (31 / 7)]])


def test_activity_change_distinguishes_product_inactivity_from_store_closures():
    from datetime import date

    from app.weekly_windows import WeeklyWindows

    start = date(2011, 1, 1).toordinal()
    boundary = date(2011, 4, 1).toordinal()
    days = list(range(start, boundary - 7))

    def activity(sales):
        return sales, np.arange(len(sales) + 1)

    regular = activity(days)
    missing = activity(days[:-12] + [boundary])
    windows = WeeklyWindows(
        {"regular": regular, "missing": missing}, ["regular", "missing"], "2011-01", "2011-05"
    )
    gap, frequency = windows.activity_change("2011-04")
    assert gap[0, 0] == 1
    assert 0 < gap[1, 0] < 1
    assert frequency[1, 0] < frequency[0, 0]
    past_only = WeeklyWindows(
        {"regular": regular, "missing": activity(days[:-12])},
        ["regular", "missing"],
        "2011-01",
        "2011-05",
    )
    np.testing.assert_equal(past_only.activity_change("2011-04"), (gap, frequency))


def test_active_day_value_changes_with_amount_while_sale_frequency_stays_fixed():
    from datetime import date

    from app.weekly_windows import WeeklyWindows

    start = date(2011, 1, 1).toordinal()
    end = date(2011, 4, 1).toordinal()
    days = list(range(start, end + 1))
    amounts = np.where(np.array(days) < end - 15, 10, 20)
    daily = {
        "growing": (days, [0, *np.cumsum(amounts)]),
        "steady": (days, np.arange(len(days) + 1) * 10),
    }
    windows = WeeklyWindows(daily, ["growing", "steady"], "2011-01", "2011-05")
    values = windows.active_day_value_change("2011-04").ravel()
    assert 1 < values[0] < 2
    assert values[1] == 1


def test_rebound_forecast_updates_only_after_repeated_sales_resume():
    from datetime import date

    from app.weekly_windows import WeeklyWindows

    start = date(2011, 1, 1).toordinal()
    boundary = date(2011, 4, 1).toordinal()
    days = np.arange(start, boundary)
    revived = days[(days < boundary - 35) | (days >= boundary - 6)]
    daily = {
        "regular": (days, np.arange(len(days) + 1) * 20),
        "revived": (revived, np.arange(len(revived) + 1) * 20),
    }
    model = WeeklyWindows(daily, list(daily), "2011-01", "2011-05")
    base = np.array([[600.0], [90.0]])
    revised = model.rebound_forecast("2011-04", 30, base)
    assert revised[1, 0] > base[1, 0]
    assert abs(revised.sum() - base.sum()) <= 1


def test_product_bias_adjustment_uses_relative_errors_and_handles_cold_start():
    from app.buyer_revenue import product_bias_adjustment

    current = np.array([[50], [50]])
    forecasts = [current, current]
    np.testing.assert_equal(product_bias_adjustment(current, [], np.empty((2, 0))), current)
    np.testing.assert_equal(
        product_bias_adjustment(current, forecasts, np.full((2, 2), 100)), current
    )
    result = product_bias_adjustment(current, forecasts, np.array([[60, 80], [40, 20]]))
    assert result[0, 0] > 50 > result[1, 0]
    assert result.sum() == 100


def test_persistent_bias_rewards_consistent_errors_and_ignores_market_scale():
    from app.buyer_revenue import persistent_bias_adjustment

    current = np.array([[100], [100]])
    forecasts = [current] * 4
    actuals = np.array([[150, 150, 150, 150], [50, 50, 50, 50]])
    stable = persistent_bias_adjustment(current, forecasts, actuals, decay=0.75)
    assert stable[0, 0] > 100 > stable[1, 0]
    assert abs(stable.sum() - current.sum()) <= 1
    np.testing.assert_equal(
        persistent_bias_adjustment(current, forecasts, actuals * [1, 2, 1, 3], decay=0.75), stable
    )
    alternating = actuals.copy()
    alternating[:, ::2] = actuals[::-1, ::2]
    mixed = persistent_bias_adjustment(current, forecasts, alternating, decay=0.75)
    assert abs(mixed[0, 0] - 100) < abs(stable[0, 0] - 100)
    np.testing.assert_equal(
        persistent_bias_adjustment(current, [], np.empty((2, 0)), decay=1.0), current
    )


def test_additive_correction_recovers_share_from_zero_and_ignores_one_spike():
    from app.buyer_revenue import additive_bias_adjustment

    current = np.array([[0], [100]])
    history = [current] * 3
    repeated_sales = np.array([[20, 20, 20], [80, 80, 80]])
    np.testing.assert_equal(
        additive_bias_adjustment(current, history, repeated_sales), [[10], [90]]
    )
    one_spike = np.array([[0, 80, 0], [100, 20, 100]])
    np.testing.assert_equal(additive_bias_adjustment(current, history, one_spike), current)


def test_volume_bias_uses_past_band_errors_and_retains_total():
    from app.buyer_revenue import volume_bias_adjustment

    current = np.arange(1, 21)[:, None] * 100
    history = [current] * 3
    actual = np.repeat(current, 3, axis=1)
    actual[:10] //= 2
    corrected = volume_bias_adjustment(current, history, actual)
    assert corrected[0, 0] < current[0, 0]
    assert corrected[-1, 0] > current[-1, 0]
    assert abs(corrected.sum() - current.sum()) <= len(current) / 2
