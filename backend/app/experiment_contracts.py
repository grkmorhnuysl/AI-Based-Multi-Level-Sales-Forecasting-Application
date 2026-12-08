"""Installed experiment contracts available for production jobs."""

import json
from importlib.resources import files

from app.model_series import indexed_month, month_index

_CONTRACTS = {"1": "experiment-v1.json"}


def contract_bytes(version):
    try:
        name = _CONTRACTS[version]
    except KeyError:
        raise ValueError(f"Unsupported experiment version: {version}") from None
    return files("app").joinpath(name).read_bytes()


def load_contract(version):
    contract = json.loads(contract_bytes(version))
    if contract["version"] != version:
        raise ValueError("Installed experiment contract has the wrong version")
    return contract


def dataset_contract(version, coverage):
    contract = load_contract(version)
    complete = set(coverage["complete_months"])
    end = month_index(max(complete)) if complete else 0
    offsets = (-23, -12, -11, -6, -5, 0)
    if end < 35 or not {indexed_month(i) for i in range(end - 23, end + 1)} <= complete:
        raise ValueError("Eğitim için son tam ayla biten 24 ardışık tam satış ayı gerekli.")
    train, dev_end, validation, validation_end, test, fit_end = (
        indexed_month(end + offset) for offset in offsets
    )
    fiscal_month = contract["fiscal_year"]["start_month"] - 1
    first = end + 1 + (fiscal_month - (end + 1) % 12) % 12
    horizon = contract["fiscal_year"]["returned_horizon"]
    if first + horizon - 1 >= 10000 * 12:
        raise ValueError("Veri kümesi için desteklenen bir mali yıl kalmadı.")
    contract.update(
        development_fit={"start": train, "end": dev_end},
        validation={"start": validation, "end": validation_end, "horizon": 6},
        test_fit={"start": train, "end": validation_end},
        test={"start": test, "end": fit_end, "horizon": 6},
        demo_fit={"start": train, "end": fit_end},
        demo_forecast={
            "start": indexed_month(first),
            "end": indexed_month(first + horizon - 1),
            "horizon": horizon,
        },
        exclude_partial_months=sorted(coverage["partial_months"]),
    )
    contract["eligibility"]["cohort_cutoff"] = dev_end
    return contract


def fiscal_policy(version, saved_contract):
    """Use the model's saved contract and reject unreleased or malformed versions."""
    load_contract(version)
    if saved_contract.get("version") != version:
        raise ValueError("Saved contract version does not match the training run")
    fiscal = saved_contract.get("fiscal_year")
    if not isinstance(fiscal, dict) or not (
        type(fiscal.get("start_month")) is int
        and 1 <= fiscal["start_month"] <= 12
        and type(fiscal.get("returned_horizon")) is int
        and fiscal["returned_horizon"] > 0
    ):
        raise ValueError("Saved contract has an invalid fiscal window")
    return fiscal
