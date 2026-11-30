"""Guard the large-invoice estimate against information from the forecast month."""

import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")
pytest.importorskip("xgboost")

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from month_start_bulk_revenue import excess_invoice_revenue  # noqa: E402


def test_excess_uses_closed_invoices_and_requires_a_supported_threshold():
    columns = ["product", "day", "revenue"]
    invoices = pd.DataFrame(
        [(0, day, 10) for day in range(210, 218)] + [(0, 390, 200), (1, 390, 500)], columns=columns
    )
    later = pd.DataFrame([(0, 400, 10000), (0, 401, 20000)], columns=columns)
    expected = excess_invoice_revenue(invoices, 400, 30, 2)

    np.testing.assert_allclose(expected, [160 / 56 * 30 * 10000, 0])
    np.testing.assert_array_equal(
        expected, excess_invoice_revenue(pd.concat([invoices, later]), 400, 30, 2)
    )
