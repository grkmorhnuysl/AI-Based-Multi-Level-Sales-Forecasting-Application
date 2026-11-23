from app.backtest_cohort import cold_start_report, freeze_cohort
from app.baselines import future_months
from app.model_series import Snapshot


def test_future_series_and_values_do_not_change_frozen_hash():
    months = future_months("2022-12", 13)
    active = dict.fromkeys(months, 10_000)
    plan = {
        "scope": "product",
        "windows": {"train": {"start": months[0]}},
        "cohort": {
            "cutoff": months[11],
            "minimum_complete_months": 12,
            "minimum_nonzero_months": 6,
        },
    }
    coverage = frozenset(months)
    first = Snapshot(coverage, frozenset(), {"product": {"active": active}})
    second = Snapshot(
        coverage,
        frozenset(),
        {
            "product": {
                "active": {**active, months[-1]: 20_000},
                "new": {months[-1]: 30_000},
            }
        },
    )
    assert freeze_cohort(first, plan) == freeze_cohort(second, plan)
    manifest, _, _ = freeze_cohort(second, plan)
    assert cold_start_report(second, manifest, months[-1], months[-1])["new"] == {
        "active_series": 1,
        "revenue_gbp": 3,
        "revenue_share_percent": 60,
    }
