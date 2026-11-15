from app.model_series import covered_series, lag_windows


def test_model_series_excludes_partial_unknown_and_future_observations():
    complete = frozenset({"2019-12", "2020-01", "2020-02", "2020-04", "2020-05"})
    observed = {"2020-01": 50, "2020-03": 500, "2020-04": 90, "2020-06": 700}
    history = covered_series(observed, complete, "2019-12", "2020-05")
    assert history == {"2020-01": 50, "2020-02": 0, "2020-04": 90, "2020-05": 0}
    assert list(lag_windows(history)) == []
    assert covered_series({"2020-06": 700}, complete, "2019-12", "2020-05") == {}


def test_feature_row_count_requires_all_three_previous_calendar_months():
    series = {"2020-01": 10, "2020-02": 0, "2020-03": 20, "2020-04": 30, "2020-06": 40}
    assert list(lag_windows(series)) == [("2020-04", 30, [20, 0, 10])]
