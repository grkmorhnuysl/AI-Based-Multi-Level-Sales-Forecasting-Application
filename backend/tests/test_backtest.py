import json

import pytest

from app.backtest import fixed_origin_rows, write_observations
from app.baselines import future_months
from app.forecast_metrics import compare
from app.forecast_promotion import predict_candidates
from app.model_series import Snapshot
from app.simple_backtest import SIMPLE_METHODS, evaluate_simple_fold

FIT = {"start": "2023-01", "end": "2023-12"}
SCORING = {"start": "2024-01", "end": "2024-12", "horizon": 12}
MONTHS = future_months("2022-12", 24)


def evaluate(future_value, partial=()):
    source = dict(zip(MONTHS, [10_000] * 11 + [30_000] + [future_value] * 12, strict=True))
    snapshot = Snapshot(frozenset(MONTHS), frozenset(partial), {"product": {"example": source}})
    return fixed_origin_rows(
        snapshot, "product", ["example"], FIT, SCORING, predict_candidates, experiment_id="fixture"
    )


def test_fixed_origin_pairs_and_never_feeds_back_actuals(tmp_path):
    rows = evaluate(20_000)
    changed = evaluate(99_000)
    for method in rows:
        assert [r.prediction for r in rows[method]] == [r.prediction for r in changed[method]]
        assert rows[method][-1].horizon == 12
    scores = compare(rows["seasonal_naive"], rows["median_12"])
    assert scores["reference"]["mae"] == 1
    assert scores["candidate"]["bias_percent"] == -50
    assert (
        compare(evaluate(0)["seasonal_naive"], evaluate(0)["median_12"])["candidate"][
            "percentage_reason"
        ]
        == "ZeroActualTotal"
    )

    path = tmp_path / "rows.jsonl"
    write_observations(path, rows)
    records = [json.loads(line) for line in path.read_text().splitlines()]
    assert len(records) == 48
    assert records[0]["experiment_id"] == "fixture"
    with pytest.raises(FileExistsError):
        write_observations(path, rows)


@pytest.mark.parametrize("month", ["2023-03", "2024-03"])
def test_rejects_partial_training_or_scoring(month):
    with pytest.raises(ValueError, match="[Cc]omplete"):
        evaluate(20_000, [month])


def test_simple_candidates_share_cohort_and_report_twelve_month_totals():
    source = dict(zip(MONTHS, [10_000] * 24, strict=True))
    snapshot = Snapshot(frozenset(MONTHS), frozenset(), {"product": {"example": source}})
    report = evaluate_simple_fold(
        snapshot, "product", ["example"], FIT, SCORING, experiment_id="fixture"
    )
    assert tuple(report) == SIMPLE_METHODS
    assert len(report) == 8
    for result in report.values():
        assert result["comparison"]["candidate"]["observations"] == 12
        assert result["comparison"]["candidate"]["mae"] == 0
        assert result["diagnostics"]["origin_totals"]["mae"] == 0


def test_research_report_uses_training_segments_and_ranks_error(tmp_path):
    source = dict(zip(MONTHS, [10_000] * 24, strict=True))
    source["2024-12"] = 110_000
    snapshot = Snapshot(frozenset(MONTHS), frozenset(), {"country": {"example": source}})
    report = evaluate_simple_fold(
        snapshot,
        "country",
        ["example"],
        FIT,
        SCORING,
        experiment_id="fixture",
        observations_path=tmp_path / "observations.jsonl",
    )
    result = report["naive"]
    assert result["segment_thresholds"]["volume"] == 120_000
    assert result["segments"]["volume/lower"]["observations"] == 12
    assert result["largest_errors"][0]["target_month"] == "2024-12"
    assert result["largest_errors"][0]["share_percent"] == 100
    assert len((tmp_path / "observations.jsonl").read_text().splitlines()) == 96
