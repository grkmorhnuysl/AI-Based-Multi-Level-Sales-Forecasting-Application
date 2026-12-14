"""Synthetic invariance checks for the frozen Iowa research forecast."""

import numpy as np
from astra_iowa import cohort, forecast
from astra_oof import predict


def test_fixed_origin_uses_only_closed_sales_and_archived_errors():
    rng = np.random.default_rng(12)
    panel = rng.gamma(2, 10, (3, 80, 60))
    panel[:, 0, :24] = 0
    mask = cohort(panel[0])
    assert not mask[0] and mask.sum() == 79
    panel[:, 1:16, 28:36] = 0
    prior, _ = forecast(panel[:, mask], 24)
    archive = [{**prior, "past": panel[0, mask, :24], "actual": panel[0, mask, 24:36]}]
    archive[0]["past"][:15, -10:] = 0

    def issue():
        selected = cohort(panel[0])
        np.testing.assert_array_equal(mask, selected)
        base, _ = forecast(panel[:, selected], 36)
        current = {
            **base,
            "past": panel[0, selected, :36],
            "actual": panel[0, selected, 36:48],
        }
        return predict(archive, current)[0]["local"]

    saved = issue()
    panel[:, :, 36:] = np.nan
    assert saved.shape == (79, 12) and np.isfinite(saved).all()
    np.testing.assert_array_equal(saved, issue())
