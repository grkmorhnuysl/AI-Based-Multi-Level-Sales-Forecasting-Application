"""Fit validation-only policies and apply them to later paired observations."""

from collections import defaultdict
from dataclasses import replace

from app.forecast_metrics import compare, summarize
from app.rolling_revenue import fit_scale


def validation_policies(
    validation, scoring, reference, segments, *, minimum_entities=5, calibration_method=None
):
    """Compare global selection, segment selection and bounded scale on a later fold."""
    if minimum_entities < 1 or set(validation) != set(scoring) or reference not in validation:
        raise ValueError("Expected the same methods and a positive segment size")
    if not validation[reference] or not scoring[reference]:
        raise ValueError("Validation and scoring must be nonempty")
    first_score_origin = min(row.origin for row in scoring[reference])
    if max(row.target_month for row in validation[reference]) > first_score_origin:
        raise ValueError("Validation must finish by the scoring origin")
    before = validation[reference][0]
    after = scoring[reference][0]
    if (before.experiment_id, before.scope, before.unit) != (
        after.experiment_id,
        after.scope,
        after.unit,
    ):
        raise ValueError("Validation and scoring must use the same experiment, scope and unit")
    if {row.entity for row in validation[reference]} != {row.entity for row in scoring[reference]}:
        raise ValueError("Validation and scoring must use the same frozen cohort")
    ordered_methods = (reference, *sorted(set(validation) - {reference}))
    for method in ordered_methods:
        compare(validation[reference], validation[method])
        compare(scoring[reference], scoring[method])

    global_method = min(ordered_methods, key=lambda name: summarize(validation[name])["mae"])
    groups = defaultdict(set)
    for row in validation[reference]:
        groups[segments[row.entity]].add(row.entity)
    methods = {}
    for group, members in groups.items():
        if len(members) >= minimum_entities:
            methods[group] = min(
                ordered_methods,
                key=lambda name: summarize(
                    row for row in validation[name] if row.entity in members
                )["mae"],
            )

    def key(row):
        return row.entity, row.origin, row.target_month

    indexed = {method: {key(row): row for row in rows} for method, rows in scoring.items()}
    segmented = [
        indexed[methods.get(segments[row.entity], global_method)][key(row)]
        for row in scoring[reference]
    ]
    calibration_method = calibration_method or global_method
    scale = fit_scale((row.actual, row.prediction) for row in validation[calibration_method])
    scale = max(0.5, min(1.5, scale))
    calibrated = [
        replace(row, prediction=row.prediction * scale) for row in scoring[calibration_method]
    ]
    return {
        "global_method": global_method,
        "segment_methods": methods,
        "scale": scale,
        "segment_sizes": {name: len(members) for name, members in sorted(groups.items())},
        "calibration_method": calibration_method,
        "uncalibrated": compare(scoring[reference], scoring[calibration_method]),
        "global": compare(scoring[reference], scoring[global_method]),
        "segmented": compare(scoring[reference], segmented),
        "calibrated": compare(scoring[reference], calibrated),
    }
