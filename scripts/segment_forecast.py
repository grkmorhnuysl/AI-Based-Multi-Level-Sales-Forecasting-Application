"""Fit a two-segment forecast policy on earlier months or issue forecasts with it."""

import argparse
import json
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd


def scores(actual, forecast):
    delta = forecast - actual
    return float(100 * abs(delta).sum() / actual.sum()), float(100 * delta.sum() / actual.sum())


def issue(frame, policy):
    if frame.month.min() <= policy["trained_through"]:
        raise ValueError("Expected forecast months after policy selection")
    fields = [policy[key] for key in ("signal", "positive", "zero")]
    if not np.isfinite(frame[fields]).all().all():
        raise ValueError("Missing signal or forecast")
    active = frame[policy["signal"]] > 0
    return np.where(active, frame[policy["positive"]], frame[policy["zero"]])


def fit(frame, signal, candidates, cutoff):
    prior = frame.loc[frame.month <= cutoff]
    # Some archives begin with feature-only months before any forecasts were issued.
    prior = prior.loc[prior[candidates].notna().any(axis=1)]
    if not np.isfinite(prior[[signal, "actual", *candidates]]).all().all():
        raise ValueError("Candidates require identical finite validation coverage")
    if prior.empty or prior.actual.sum() <= 0:
        raise ValueError("Expected positive historical revenue")
    active = prior[signal] > 0
    options = []
    for positive, zero in product(candidates, repeat=2):
        forecast = np.where(active, prior[positive], prior[zero])
        wape, bias = scores(prior.actual, forecast)
        options.append(((abs(bias) > 5, wape, positive != zero), positive, zero))
    _, positive, zero = min(options)
    return dict(signal=signal, positive=positive, zero=zero, trained_through=cutoff)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    train = commands.add_parser("fit")
    train.add_argument("cutoff")
    train.add_argument("signal")
    train.add_argument("candidates", nargs="+")
    for command in (train, commands.add_parser("issue")):
        command.add_argument("--input", type=Path, required=True)
        command.add_argument("--output", type=Path, required=True)
    commands.choices["issue"].add_argument("--policy", type=Path, required=True)
    args = cli.parse_args()
    data = pd.read_csv(args.input, dtype={"product": str})
    if data.duplicated(["month", "product"]).any():
        cli.error("Duplicate product-month")
    if args.command == "fit":
        policy = fit(data, args.signal, args.candidates, args.cutoff)
        with args.output.open("x") as stream:
            json.dump(policy, stream, indent=2)
    else:
        policy = json.loads(args.policy.read_text())
        data[["month", "product"]].assign(forecast=issue(data, policy)).to_csv(
            args.output, index=False, mode="x")
