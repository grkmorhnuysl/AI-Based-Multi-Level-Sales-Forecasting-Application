"""Check the five-point day-seven improvement and total-bias gates."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

KEYS = ["month", "product"]
CONTROL_MONTHS = [f"2011-{month:02d}" for month in range(6, 12)]


def read_panel(path, forecast):
    columns = [*KEYS, "observed", "actual", forecast]
    panel = pd.read_csv(path, dtype={"product": str}, usecols=columns)
    panel = panel.loc[panel.month.isin(CONTROL_MONTHS)].sort_values(
        KEYS, ignore_index=True
    )
    if len(panel) != 14418 or panel.duplicated(KEYS).any():
        raise ValueError("Expected 14,418 unique original control rows")
    if not panel.groupby("month")["product"].nunique().eq(2403).all():
        raise ValueError("Expected 2,403 original products in every control month")
    if not np.isfinite(panel[["observed", "actual", forecast]]).all().all():
        raise ValueError("Expected finite actuals and forecasts")
    if (panel[forecast] + 1e-8 < panel.observed).any():
        raise ValueError("Forecast cannot be below already observed revenue")
    return panel


def verify(reference, candidate, column):
    baseline = read_panel(reference, "forecast")
    challenger = read_panel(candidate, column)
    pd.testing.assert_frame_equal(
        challenger[[*KEYS, "observed", "actual"]],
        baseline[[*KEYS, "observed", "actual"]],
    )
    total = baseline.actual.sum()
    baseline_error = baseline.forecast - baseline.actual
    candidate_error = challenger[column] - challenger.actual
    before = 100 * baseline_error.abs().sum() / total
    after = 100 * candidate_error.abs().sum() / total
    bias = 100 * candidate_error.sum() / total
    return {
        "control_rows": len(challenger),
        "basis_wape": before,
        "target_wape": before - 5,
        "candidate_wape": after,
        "improvement_points": before - after,
        "candidate_bias": bias,
        "meets_wape": bool(before - after >= 5),
        "meets_bias": bool(abs(bias) <= 5),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("column")
    report = verify(**vars(parser.parse_args()))
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["meets_wape"] and report["meets_bias"] else 1)
