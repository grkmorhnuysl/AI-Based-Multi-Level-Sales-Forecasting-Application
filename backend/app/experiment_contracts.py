"""Installed experiment contracts available for production jobs."""

import json
from importlib.resources import files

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
