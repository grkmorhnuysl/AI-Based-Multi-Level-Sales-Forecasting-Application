import json

import pytest

from app.forecast_jobs import EXPERIMENT
from app.model_series import Snapshot
from app.pooled_features import prepare_pooled_features, save_pooled_features


def test_features_are_lagged_scoped_and_cutoff_locked(tmp_path):
    experiment = {
        **EXPERIMENT,
        "development_fit": {"start": "2020-01", "end": "2020-06"},
        "eligibility": {"cohort_cutoff": "2020-06", "covered_months": 4, "nonzero_months": 2},
        "pooled_xgboost": {
            **EXPERIMENT["pooled_xgboost"],
            "minimum_entities": 1,
            "minimum_feature_rows": 1,
        },
    }
    complete = frozenset(f"2020-{month:02d}" for month in range(1, 9)) - {"2020-05"}
    before = {"2020-01": 100, "2020-03": 300, "2020-04": 400, "2020-06": 600}
    older = Snapshot(complete, frozenset({"2020-05"}), {"product": {"P": before}})
    newer = Snapshot(
        complete,
        older.partial,
        {
            "product": {
                "P": {**before, "2020-05": 50000, "2020-07": 90000},
                "A-future": {"2020-07": 100000},
                "C-sparse": {"2020-06": 100},
            }
        },
    )
    first = prepare_pooled_features(older, experiment, "product")
    after = prepare_pooled_features(newer, experiment, "product")
    assert after == first
    assert after.eligible_entities == ("P",)
    assert after.fitted_codes == {"P": 0}
    assert after.candidate
    assert len(after.rows) == 1
    row = after.rows[0]
    assert row.target_month == "2020-04"
    assert row.actual_units == 400
    assert (row.lag_1_units, row.lag_2_units, row.lag_3_units) == (300, 0, 100)
    assert row.previous_three_mean_units == pytest.approx(400 / 3)
    assert row.month_sin == pytest.approx(1)
    assert row.month_cos == pytest.approx(0, abs=1e-12)
    save_pooled_features(after, tmp_path, "a" * 64)
    manifest = json.loads((tmp_path / "product-revenue.cohort.json").read_text())
    assert manifest["unknown_entity_policy"] == "reject_unseen_entity"
    assert manifest["canonical_sha256"] == "a" * 64
    save_pooled_features(after, tmp_path, "a" * 64)
    with pytest.raises(ValueError, match="Frozen experiment"):
        save_pooled_features(after, tmp_path, "b" * 64)
    with pytest.raises(ValueError, match="configured pooled scope"):
        prepare_pooled_features(newer, experiment, "company")
