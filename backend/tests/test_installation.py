"""Verify the installed distribution rather than relying on a source-path override."""

from importlib.metadata import distribution
from pathlib import Path

import app


def test_distribution_exposes_shared_application_package():
    installed = distribution("sales-forecasting-backend")
    assert installed.metadata["Name"] == "sales-forecasting-backend"
    assert Path(app.__file__).is_file()
    assert installed.metadata["Requires-Python"] == "<3.13,>=3.12"
