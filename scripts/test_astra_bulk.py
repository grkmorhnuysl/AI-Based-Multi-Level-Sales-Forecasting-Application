import numpy as np
import pandas as pd
from astra_bulk import design_at, forecast, invoice_data, open_orders


def test_shipment_as_of():
    data = pd.DataFrame(
        {
            "product_id": ["a", "a", "a", "b", "future"],
            "order_at": pd.to_datetime(
                ["2015-12-30", "2016-01-10", "2016-12-20", "2016-12-31", "2017-01-02"]
            ),
            "shipped_at": pd.to_datetime(
                ["2016-01-01", "2016-01-12", "2017-01-01", "2017-01-02", "2017-01-05"]
            ),
            "line_amount": [100, 50, 35, 12, 99],
            "scheduled_ship_days": [2, 2, 3, 1, 3],
            "final_status": ["OK"] * 5,
        }
    )
    start = pd.Period("2017-01")
    out = open_orders(data, start)
    assert list(out["keys"]) == ["a", "b"]
    assert list(out["reference"][:, 0]) == [150, 0]
    assert list(out["updated"][:, 0]) == [85, 12]
    data.loc[data.shipped_at >= start.start_time, "shipped_at"] += pd.Timedelta(
        days=100
    )
    data["final_status"] = "cancelled"
    data.loc[data.order_at >= start.start_time, "line_amount"] = 99999
    for k, v in open_orders(data, start).items():
        np.testing.assert_array_equal(v, out[k])


def test_bulk_future_invariance():
    rng = np.random.default_rng(4)
    d = pd.DataFrame(
        [
            (str(i), str(i // 2), m, rng.integers(1, 100) * 10000, m * 100 + i // 2)
            for m in range(24)
            for i in range(40)
            if m % 2 == 0 or rng.random() < 0.4
        ],
        columns=["product_id", "customer_id", "month", "units", "invoice_no"],
    )
    d["sale_date"] = [
        pd.Timestamp("2009-12-01") + pd.DateOffset(months=m) for m in d.month
    ]
    altered = d.copy()
    altered.loc[d.month >= 12, "units"] *= 100
    altered.loc[d.month >= 12, "product_id"] = "new"
    for scope in ("product", "customer"):
        a = forecast(d, scope)
        b = forecast(altered, scope)
        for k in (0, 1, 2, 4):
            np.testing.assert_array_equal(a[k], b[k])
        for name, p in a[3].items():
            np.testing.assert_array_equal(p, b[3][name])
        assert (a[4] <= a[3]["split"]).all()

    def inner(df):
        frame = invoice_data(df, "product")
        values = frame.groupby(["id", "month"]).units.sum().unstack(fill_value=0)
        return design_at(frame, values, 6)

    before = inner(d)
    d.loc[d.month >= 6, "units"] *= 100
    for x, y in zip(before, inner(d), strict=True):
        np.testing.assert_array_equal(x, y)
