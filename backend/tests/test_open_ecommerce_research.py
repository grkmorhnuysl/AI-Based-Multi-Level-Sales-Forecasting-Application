import json
from pathlib import Path

import numpy as np
import pytest

from app.open_ecommerce_research import (
    analog_features,
    load_purchases,
    months_in,
    run_test,
    select,
    training_examples,
)

HEADER = "Order Date,Purchase Price Per Unit,Quantity,ASIN/ISBN (Product Code),Survey ResponseID\n"


def research_plan():
    path = (
        Path(__file__).resolve().parents[2] / "docs/contracts/open-ecommerce-annual-research.json"
    )
    return json.loads(path.read_bytes())


def test_loader_skips_holdout_values_before_parsing_and_keeps_exact_usd(tmp_path):
    path = tmp_path / "purchases.csv"
    path.write_text(
        HEADER + "2020-01-01,1.25,2.0,P,C\n2020-02-01,not-inspected,not-inspected,Q,D\n",
        encoding="utf-8",
    )
    snapshot, exclusions = load_purchases(path, ("2020-01",))

    assert not exclusions
    assert snapshot.series["product"] == {"P": {"2020-01": 25000}}
    assert snapshot.series["customer"] == {"C": {"2020-01": 25000}}


def test_analog_features_and_labels_use_only_the_available_window():
    history = np.array([[10000] * 12 + [20000] + [30000] * 11])
    inputs, labels, _ = training_examples(history[:, :13], research_plan())
    expected, scale = analog_features(history[:, :12], 1)

    np.testing.assert_array_equal(inputs, expected)
    np.testing.assert_array_equal(labels, [20000 / scale[0]])


def test_sealed_evaluation_rejects_tampering_and_a_second_test_open(tmp_path):
    plan = research_plan()
    plan["model"]["rounds"] = 2
    dates = [month for period in plan["windows"].values() for month in months_in(period)]
    data = tmp_path / "purchases.csv"
    data.write_text(
        HEADER
        + "".join(f"{month}-01,{11 + index % 8},1,P,C\n" for index, month in enumerate(dates)),
        encoding="utf-8",
    )
    directory, ledger = tmp_path / "evaluation", tmp_path / "ledger"
    key = {"synthetic": True}
    select(plan, data, directory, key)
    validation = directory / "validation.json"
    original = validation.read_bytes()
    validation.write_bytes(original + b"\n")
    with pytest.raises(ValueError, match="Changed locked artifact"):
        run_test(plan, data, directory, ledger, key)
    assert not (directory / "test-receipt.json").exists()

    validation.write_bytes(original)
    run_test(plan, data, directory, ledger, key)
    report = json.loads((directory / "test.json").read_bytes())
    assert report["scopes"]["product"]["metrics"]["seasonal_naive"]["12"]["unit"] == "USD"
    with pytest.raises(FileExistsError, match="already opened"):
        run_test(plan, data, directory, ledger, key)
