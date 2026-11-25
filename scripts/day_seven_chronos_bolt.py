"""Evaluate an external Chronos-Bolt ONNX forecast at the frozen day-seven cutoff."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import onnxruntime as ort
import pandas as pd
from product_month_start_revenue import load_sales


def load_model(directory):
    metadata = json.loads((directory / "config.json").read_text(encoding="utf-8"))
    model = directory / "model.onnx"
    with model.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != metadata["files"]["onnx/model.onnx"]["sha256"]:
        raise ValueError("ONNX weights do not match the exporter manifest")
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    options.inter_op_num_threads = 1
    return ort.InferenceSession(
        str(model), sess_options=options, providers=["CPUExecutionProvider"]
    )


def forecast(session, history):
    forecasts = []
    for first in range(0, len(history), 64):
        observed = history[first : first + 64].astype(np.float32)
        center = observed.mean(axis=1, keepdims=True)
        scale = np.maximum(1e-5, observed.std(axis=1, keepdims=True))
        context = np.zeros((len(observed), 2048), dtype=np.float32)
        mask = np.zeros_like(context)
        context[:, -observed.shape[1] :] = (observed - center) / scale
        mask[:, -observed.shape[1] :] = 1
        output = session.run(["quantiles"], {"context": context, "mask": mask})[0]
        forecasts.append(np.maximum(0, output * scale[:, None, :] + center[:, None, :]))
    return np.concatenate(forecasts)


def weekly_prediction(session, history, horizon):
    days = history.shape[1]
    weeks = history[:, days % 7 :].reshape(len(history), -1, 7).sum(axis=2)
    prediction = forecast(session, weeks)
    blocks, tail = divmod(horizon, 7)
    amount = prediction[:, :, :blocks].sum(axis=2)
    if tail:
        recent = history[:, -84:].reshape(len(history), -1, 7)
        global_weekday = recent.sum(axis=(0, 1))
        early_share = global_weekday[:tail].sum() / global_weekday.sum()
        amount += prediction[:, :, blocks] * early_share
    return amount


def observed_unit_price(cash, units, cut, window):
    recent = slice(max(0, cut - window), cut)
    count = units[:, recent].sum(axis=1)
    older_count = units[:, :cut].sum(axis=1)
    older_price = cash[:, :cut].sum(axis=1) / np.maximum(1, older_count)
    return np.divide(
        cash[:, recent].sum(axis=1), count, out=older_price, where=count > 0
    )


def evaluate(model_directory, sales_path, source, output, quantity=False):
    rows = pd.read_csv(source, dtype={"product": str}).sort_values(
        ["month", "product"], ignore_index=True
    )
    products = rows["product"].unique()
    dates = pd.date_range(
        "2009-12-01", pd.Period(rows.month.max()).end_time.normalize()
    )
    sales = load_sales(sales_path, products, dates)
    cash = sales["revenue"]
    session = load_model(model_directory)
    options = {}
    for month, group in rows.groupby("month"):
        period = pd.Period(month)
        begin = dates.get_loc(period.start_time)
        cut = begin + 7
        end = begin + period.days_in_month
        seen = group.observed.to_numpy()
        np.testing.assert_allclose(cash[:, begin:cut].sum(axis=1), seen, atol=1e-4)
        np.testing.assert_allclose(
            cash[:, begin:end].sum(axis=1), group.actual, atol=1e-4
        )
        reference = group.forecast.to_numpy() - seen
        anchor = group.d4_q0_alloc.to_numpy() - seen
        if quantity:
            units = sales["quantity"]
            projected = weekly_prediction(session, units[:, :cut], end - cut)
            candidates = {
                f"weekly_quantity_price{window}": projected
                * observed_unit_price(cash, units, cut, window)[:, None]
                for window in (28, 84)
            }
        else:
            candidates = {
                "daily": forecast(session, cash[:, :cut])[:, :, : end - cut].sum(
                    axis=2
                ),
                "weekly": weekly_prediction(session, cash[:, :cut], end - cut),
            }
        for kind, amount in candidates.items():
            for q in (0.5, 0.6, 0.7):
                estimate = amount[:, int(q * 10) - 1]
                allocated = estimate * reference.sum() / estimate.sum()
                for stage, value in (
                    ("allocated", allocated),
                    ("blend", (allocated + anchor) / 2),
                ):
                    name = f"chronos_{kind}_q{q}_{stage}"
                    options.setdefault(name, np.empty(len(rows)))[group.index] = (
                        seen + value
                    )
        print(month, flush=True)
    select = rows.month.le("2011-05")
    for name, forecasted in options.items():
        rows[name] = forecasted
        error = forecasted - rows.actual
        print(
            name,
            *[
                (
                    100 * error[mask].abs().sum() / rows.actual[mask].sum(),
                    100 * error[mask].sum() / rows.actual[mask].sum(),
                )
                for mask in (select, ~select)
            ],
        )
    rows.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("model_directory", "sales_path", "source", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--quantity", action="store_true")
    evaluate(**vars(parser.parse_args()))
