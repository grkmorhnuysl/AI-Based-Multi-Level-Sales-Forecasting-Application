"""Build a development-only cohort and separately count excluded series."""

from app.experiment_v2 import digest
from app.model_series import month_index


def freeze_cohort(snapshot, experiment):
    rules = experiment["cohort"]
    start = experiment["windows"]["train"]["start"]
    cutoff = rules["cutoff"]
    months = sorted(m for m in snapshot.complete - snapshot.partial if start <= m <= cutoff)
    if len(months) != month_index(cutoff) - month_index(start) + 1:
        raise ValueError("Development coverage must be consecutive and complete")
    eligible, short = [], 0
    for entity, series in sorted(snapshot.series[experiment["scope"]].items()):
        first = min((month for month in series if month <= cutoff), default=None)
        if first is None:
            continue
        available = [month for month in months if month >= first]
        if (
            len(available) >= rules["minimum_complete_months"]
            and sum(series.get(month, 0) > 0 for month in available)
            >= rules["minimum_nonzero_months"]
        ):
            eligible.append(entity)
        else:
            short += 1
    manifest = {"scope": experiment["scope"], "cutoff": cutoff, "entities": eligible}
    return manifest, digest(manifest), short


def cold_start_report(snapshot, manifest, start, end):
    """Count outside-cohort volume without returning entity identifiers."""
    cohort = set(manifest["entities"])
    source = snapshot.series[manifest["scope"]]
    complete = snapshot.complete - snapshot.partial
    if (
        sum(start <= month <= end for month in complete)
        != month_index(end) - month_index(start) + 1
    ):
        raise ValueError("Cold-start scoring requires a complete window")
    groups = {"new": [0, 0], "insufficient_history": [0, 0], "frozen": [0, 0]}
    for entity, series in source.items():
        volume = sum(value for month, value in series.items() if start <= month <= end)
        if not volume:
            continue
        existing = any(month <= manifest["cutoff"] for month in series)
        label = "frozen" if entity in cohort else "insufficient_history" if existing else "new"
        groups[label][0] += 1
        groups[label][1] += volume
    total = sum(volume for _, volume in groups.values())
    return {
        label: {
            "active_series": count,
            "revenue_gbp": volume / 10_000,
            "revenue_share_percent": 100 * volume / total if total else None,
        }
        for label, (count, volume) in groups.items()
    }
