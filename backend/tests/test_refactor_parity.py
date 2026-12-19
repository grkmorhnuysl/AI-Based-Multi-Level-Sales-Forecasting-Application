"""Düzenleme öncesinde alınan sabit örneklerle yöntemlerin ve seçim yolunun kontrolü."""

import json
import random
from pathlib import Path

from app import automl
from app.model_series import indexed_month, month_index


def test_model_paths_and_selection():
    expected = json.loads(Path(__file__).with_name("model_paths.json").read_text())
    rng = random.Random(42)
    months = [indexed_month(month_index("2018-01") + i) for i in range(84)]
    quantities = dict(zip(months, range(1, 85), strict=True))
    examples = {
        "trend": [(100 + i + rng.randint(0, 8) + 20 * (i % 12)) * 10000 for i in range(84)],
        "gaps": [0 if i % 3 else i * 10000 for i in range(84)],
        "zero": [0] * 84,
    }
    for label, values in examples.items():
        paths = {key: automl._fit(key, months, values, {}, quantities).path for key in automl.IDS}
        assert paths == expected[label]
        if label == "zero":
            continue
        series = dict(zip(months, values, strict=True))
        for scope in automl.SCOPES:
            for mode, key in [("auto", None), ("manual", "theta")]:
                model, report = automl.run(series, scope, mode, key, quantities=quantities)
                metrics = report["results"][model.algorithm]["metrics"]
                assert [model.algorithm, model.path, report["origins"], metrics] == expected[
                    label + scope + mode
                ]
