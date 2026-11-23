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
