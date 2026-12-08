"""Day-seven Olist forecasts from pending deliveries and not-yet-placed orders."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from olist_delivery_revenue import DELIVERED, EXPECTED, PURCHASE, aggregate, load
from olist_model_benchmark import (
    CONTROL_END,
    VALIDATION_END,
    VALIDATION_START,
    full_metrics,
    write,
)

APPROVED = "order_approved_at"
CARRIER = "order_delivered_carrier_date"


def days(delta):
    return delta.dt.total_seconds().to_numpy() / 86400


def monthly_snapshot(rows, products, month, distribution=False, issue=None):
    if issue is None:
        start = month.start_time
        cutoff = start + pd.Timedelta(days=7)
        end = (month + 1).start_time
    else:
        cutoff = issue
        start = cutoff - pd.Timedelta(days=7)
        end = cutoff + pd.Timedelta(days=23)
    remaining_days = (end - cutoff).days
    seen = rows[PURCHASE].lt(cutoff)
    delivered_before = rows[DELIVERED].lt(cutoff)
    in_month = rows[DELIVERED].between(start, end, inclusive="left")
    backlog = rows.loc[seen & ~delivered_before].copy()
    # Shipping events are usable only after their timestamps. Do not use final status.
    approved = backlog[APPROVED].where(backlog[APPROVED] < cutoff)
    carrier = backlog[CARRIER].where(backlog[CARRIER] < cutoff)
    age = days(cutoff - backlog[PURCHASE])
    pending_features = np.column_stack(
        [
            age,
            days(cutoff - approved),
            days(cutoff - carrier),
            days(backlog[EXPECTED] - cutoff),
            days(backlog[EXPECTED] - backlog[PURCHASE]),
            np.log1p(backlog.price.to_numpy()),
            np.minimum(age, 180),
            np.full(len(backlog), remaining_days),
        ]
    )
    if distribution:
        matured = rows.loc[
            rows[PURCHASE].between(
                cutoff - pd.Timedelta(days=120),
                cutoff - pd.Timedelta(days=35),
                inclusive="left",
            )
        ].copy()
        duration = days(
            matured[DELIVERED].where(matured[DELIVERED] < cutoff) - matured[PURCHASE]
        )
        matured["fast"] = duration <= 10
        matured["on_time"] = duration <= 28
        seller = matured.groupby("seller_id").agg(
            fast=("fast", "sum"), on_time=("on_time", "sum"), count=("fast", "size")
        )
        seller = seller.reindex(backlog.seller_id).fillna(0)
        pending_features = np.column_stack(
            [
                pending_features,
                (seller.fast + 15 * matured.fast.mean()) / (seller["count"] + 15),
                (seller.on_time + 15 * matured.on_time.mean()) / (seller["count"] + 15),
                np.log1p(seller["count"]),
                backlog[PURCHASE].dt.day_of_week,
                days(carrier - approved),
                days(carrier - backlog[PURCHASE]),
            ]
        )
    labels = (
        backlog[DELIVERED].between(cutoff, end, inclusive="left").to_numpy(dtype=float)
    )
    observed = aggregate(rows.loc[delivered_before & in_month], products)
    product_orders = rows.loc[seen & rows.product_id.isin(products)]
    windows = [
        aggregate(
            product_orders.loc[
                product_orders[PURCHASE].ge(cutoff - pd.Timedelta(days=length))
            ],
            products,
        )
        / length
        for length in (7, 14, 28, 56, 84)
    ]
    purchase_rates = np.column_stack(windows)
    pace = purchase_rates @ np.array([0.30, 0, 0.35, 0.25, 0.10])
    scale = np.maximum(8, 14 * pace)
    # All sales inputs are visible on the seventh day. Only the label uses later purchases.
    year_ago = start - pd.DateOffset(years=1)
    season = aggregate(
        product_orders.loc[
            product_orders[PURCHASE].between(
                year_ago, year_ago + pd.DateOffset(months=1), inclusive="left"
            )
        ],
        products,
    )
    near = aggregate(backlog.loc[backlog[EXPECTED].lt(end)], products)
    future_features = np.column_stack(
        [
            np.log1p(scale),
            observed / scale,
            *(14 * purchase_rates / scale[:, None]).T,
            season / scale,
            near / scale,
            np.full(len(products), remaining_days),
            np.full(len(products), np.sin(month.month * np.pi / 6)),
            np.full(len(products), np.cos(month.month * np.pi / 6)),
        ]
    )
    if distribution:
        counts = [
            aggregate(
                product_orders.loc[
                    product_orders[PURCHASE].ge(cutoff - pd.Timedelta(days=length))
                ],
                products,
                "order_id",
            )
            for length in (7, 28, 84)
        ]
        gap_days = days(
            cutoff
            - product_orders.groupby("product_id")[PURCHASE].max().reindex(products)
        )
        future_features = np.column_stack(
            [
                future_features,
                *[np.log1p(count) for count in counts],
                np.minimum(gap_days, 365),
                np.log1p(purchase_rates[:, 2] * 28 / np.maximum(counts[1], 1)),
            ]
        )
    future_actual = aggregate(rows.loc[~seen & in_month], products)
    future_count = aggregate(rows.loc[~seen & in_month], products, "order_id")
    last_84 = product_orders.loc[
        product_orders[PURCHASE].ge(cutoff - pd.Timedelta(days=84))
    ]
    unit_prices = last_84.groupby("product_id").price.median().reindex(products)
    all_price = product_orders.groupby("product_id").price.median().reindex(products)
    unit_prices = (
        unit_prices.fillna(all_price).fillna(product_orders.price.median()).fillna(0)
    )
    actual = aggregate(rows.loc[in_month], products)
    return {
        "pending_features": pending_features,
        "pending_labels": labels,
        "pending_price": backlog.price.to_numpy(),
        "pending_product": backlog.product_id.to_numpy(),
        "pending_order": backlog.order_id.to_numpy(),
        "future_features": future_features,
        "pace": pace,
        "scale": scale,
        "observed": observed,
        "actual": actual,
        "future_actual": future_actual,
        "future_count": future_count,
        "unit_price": unit_prices.to_numpy(),
        "due": near,
        "closed_at": end,
    }


def distribution_forecasts(
    current, products, probability, future_quantiles, levels, counts=None
):
    rng = np.random.default_rng(42)
    draws = 1024
    indices = products.get_indexer(current["pending_product"])
    item_mask = indices >= 0
    product_rows = indices[item_mask]
    order_indices, order_ids = pd.factorize(current["pending_order"][item_mask])
    order_draw = rng.random((len(order_ids), draws), dtype=np.float32)
    uniforms = rng.random((len(products), draws))
    product_draws = np.zeros_like(uniforms)
    prices = current["pending_price"][item_mask]
    threshold = probability[item_mask]
    np.add.at(
        product_draws,
        product_rows,
        prices[:, None] * (order_draw[order_indices] < threshold[:, None]),
    )
    crossing_free = np.sort(np.column_stack(future_quantiles), axis=1)
    future_draws = np.stack(
        [
            np.interp(uniform, levels, values)
            for uniform, values in zip(uniforms, crossing_free, strict=True)
        ]
    )
    distributions = {"joint": product_draws + future_draws}
    if counts is not None:
        poisson, nonzero, excess = counts
        intensity = rng.gamma(
            2.0, np.maximum(0, poisson[:, None]) / 2, size=uniforms.shape
        )
        mixed_poisson = rng.poisson(intensity)
        hurdle = (uniforms < nonzero[:, None]) * (
            1 + rng.poisson(np.maximum(0, excess[:, None]), size=uniforms.shape)
        )
        prices = current["unit_price"][:, None]
        distributions["count"] = product_draws + mixed_poisson * prices
        distributions["hurdle"] = product_draws + hurdle * prices
    return {
        f"{name}_q{int(alpha * 100)}": current["observed"]
        + np.quantile(values, alpha, axis=1)
        for name, values in distributions.items()
        for alpha in (0.45, 0.5, 0.55, 0.6, 0.65)
    }


def predictions(
    history, current, products, device, models=None, distribution=False, counts=False
):
    settings = {
        "tree_method": "hist",
        "device": device,
        "eta": 0.05,
        "max_depth": 4,
        "nthread": 2,
        "seed": 42,
    }

    def train(name, x, y, sample_weights, future, loss, **kwargs):
        model = xgb.train(
            {**settings, "objective": loss, **kwargs},
            xgb.DMatrix(x, label=y, weight=sample_weights, nthread=2),
            115,
        )
        if device == "cuda" and not json.loads(model.save_config())["learner"][
            "generic_param"
        ]["device"].startswith("cuda"):
            raise RuntimeError("GPU requested, but XGBoost selected CPU")
        if models is not None:
            model.save_model(models / f"{name}.ubj")
        return model.predict(xgb.DMatrix(future, nthread=2))

    pending_x = np.concatenate([r["pending_features"] for r in history])
    pending_y = np.concatenate([r["pending_labels"] for r in history])
    prices = np.concatenate([r["pending_price"] for r in history])
    probs = train(
        "pending-unweighted",
        pending_x,
        pending_y,
        None,
        current["pending_features"],
        "binary:logistic",
    )
    weighted = train(
        "pending-value-weighted",
        pending_x,
        pending_y,
        np.sqrt(prices),
        current["pending_features"],
        "binary:logistic",
    )
    p = (probs + weighted) / 2
    pending = {}
    for name, value in {
        "soft": p,
        "sharp": np.clip((p - 0.24) / 0.52, 0, 1),
        "hard": (p >= 0.5).astype(float),
    }.items():
        by_product = pd.Series(
            value * current["pending_price"], index=current["pending_product"]
        )
        pending[name] = (
            by_product.groupby(level=0).sum().reindex(products, fill_value=0).to_numpy()
        )

    past = history
    future_x = np.concatenate([r["future_features"] for r in past])
    scale = np.concatenate([r["scale"] for r in past])
    target = np.concatenate([r["future_actual"] / r["scale"] for r in past])
    features = current["future_features"]
    future = {}
    levels = (
        (0.2, 0.35, 0.5, 0.65, 0.8, 0.9, 0.98) if distribution else (0.5, 0.65, 0.8)
    )
    for alpha in levels:
        name = f"q{int(alpha * 100)}"
        forecast = train(
            f"future-{name}",
            future_x,
            target,
            scale,
            features,
            "reg:quantileerror",
            quantile_alpha=alpha,
        )
        future[name] = np.maximum(0, forecast) * current["scale"]
    raw = train(
        "future-log", future_x, np.log1p(target), scale, features, "reg:squarederror"
    )
    future["log"] = np.maximum(0, np.expm1(raw)) * current["scale"]
    # Separate the total from its product distribution using closed-month conversion.
    recent = history[-3:]
    rate_amount = sum(r["future_actual"].sum() for r in recent)
    rate_base = sum(r["pace"].sum() for r in recent)
    volume_target = current["pace"].sum() * rate_amount / max(rate_base, 1.0)
    if current["pace"].sum() > 0:
        future["pace"] = current["pace"] * volume_target / current["pace"].sum()
    else:
        future["pace"] = current["pace"]
    forecast = (future["log"] + future["q65"]) / 2
    future["blend"] = forecast
    if forecast.sum() > 0:
        future["balanced"] = forecast * (
            0.5 + 0.5 * np.clip(volume_target / forecast.sum(), 0.65, 2.0)
        )
    else:
        future["balanced"] = forecast
    forecast = {
        f"{pending_name}_{future_name}": current["observed"]
        + pending_part
        + future_part
        for pending_name, pending_part in pending.items()
        for future_name, future_part in future.items()
    }
    if distribution:
        quantiles = [future[f"q{int(alpha * 100)}"] for alpha in levels]
        predictive_counts = None
        if counts:
            count = np.concatenate([row["future_count"] for row in past])
            active = count > 0
            mean_count = train(
                "future-count-mean", future_x, count, None, features, "count:poisson"
            )
            nonzero = train(
                "future-count-occurrence",
                future_x,
                active.astype(float),
                None,
                features,
                "binary:logistic",
            )
            excess = train(
                "future-count-given-occurrence",
                future_x[active],
                count[active] - 1,
                None,
                features,
                "count:poisson",
            )
            predictive_counts = (mean_count, nonzero, excess)
        forecast.update(
            distribution_forecasts(
                current, products, p, quantiles, levels, predictive_counts
            )
        )
    return forecast


def freeze(validation, fields):
    def rank(name):
        result = full_metrics(validation, name)
        return abs(result["bias"]) > 5, result["wape"], name

    decomposition = min((name for name in fields if name != "reference"), key=rank)
    winner = min(fields, key=rank)
    counts = [
        name for name in fields if name.startswith("hurdle_q") and "_ref" not in name
    ]
    return {
        "best": winner,
        "best_wape": min(
            fields, key=lambda name: full_metrics(validation, name)["wape"]
        ),
        "best_hurdle": (
            min(counts, key=lambda name: full_metrics(validation, name)["wape"])
            if counts
            else None
        ),
        "decomposition": decomposition,
        "validation": {name: full_metrics(validation, name) for name in fields},
    }


def benchmark(
    source,
    previous,
    output,
    device,
    distribution=False,
    rolling=False,
    counts=False,
    held_products=False,
):
    if counts and not distribution:
        raise ValueError("Count forecasts require --distribution")
    if held_products and not counts:
        raise ValueError("Held products require --counts")
    output.mkdir(parents=True, exist_ok=False)
    model_dir = output / "models"
    model_dir.mkdir()
    rows = load(source).merge(
        pd.read_csv(
            source / "olist_orders_dataset.csv.gz",
            usecols=["order_id", APPROVED, CARRIER],
            parse_dates=[APPROVED, CARRIER],
        ),
        on="order_id",
        validate="many_to_one",
    )
    if distribution:
        rows = rows.merge(
            pd.read_csv(
                source / "olist_order_items_dataset.csv.gz",
                usecols=["order_id", "order_item_id", "seller_id"],
            ),
            on=["order_id", "order_item_id"],
            validate="one_to_one",
        )
    ranked = (
        rows.loc[
            rows[DELIVERED].between(
                pd.Timestamp("2017-01-01"), pd.Timestamp("2017-07-01"), inclusive="left"
            )
        ]
        .groupby("product_id")
        .price.sum()
        .nlargest(1000 if held_products else 500)
        .index
    )
    products, held = ranked[:500], ranked[500:]
    reference = pd.read_csv(
        previous, usecols=["month", "product", "quantile65"], dtype={"product": str}
    ).rename(columns={"quantile65": "reference"})
    historical = []
    weekly = []
    next_issue = pd.Timestamp("2017-02-08")
    results = []
    transfer = []
    policy = None

    def exclude_held_deliveries(snapshot):
        eligible = ~np.isin(snapshot["pending_product"], held)
        return {
            name: value[eligible] if name.startswith("pending_") else value
            for name, value in snapshot.items()
        }

    for month in pd.period_range("2017-02", CONTROL_END, freq="M"):
        label = str(month)
        snapshot = monthly_snapshot(rows, products, month, distribution)
        if label >= VALIDATION_START:
            if rolling:
                cutoff = month.start_time + pd.Timedelta(days=7)
                while next_issue + pd.Timedelta(days=23) <= cutoff:
                    weekly.append(
                        monthly_snapshot(
                            rows,
                            products,
                            next_issue.to_period("M"),
                            distribution,
                            issue=next_issue,
                        )
                    )
                    next_issue += pd.Timedelta(days=9)
                eligible = sorted(
                    historical + weekly, key=lambda sample: sample["closed_at"]
                )
                assert all(sample["closed_at"] <= cutoff for sample in eligible)
                training = eligible[-34:]
            else:
                training = historical[-9:]
            if held_products:
                training = [exclude_held_deliveries(sample) for sample in training]
            issued = predictions(
                training,
                snapshot,
                products,
                device,
                model_dir if label == CONTROL_END else None,
                distribution,
                counts,
            )
            frame = pd.DataFrame(
                {
                    "month": label,
                    "product": products,
                    "actual": snapshot["actual"],
                    "observed": snapshot["observed"],
                    **issued,
                }
            )
            frame = frame.merge(
                reference, on=["month", "product"], validate="one_to_one"
            )
            if len(frame) != len(products):
                raise ValueError("Reference panel does not contain the same products")
            fields = [*issued, "reference"]
            blended = {}
            for name in issued:
                for ratio in (0.25, 0.5, 0.75):
                    column = f"{name}_ref{int(ratio * 100)}"
                    blended[column] = (
                        frame[name] * (1 - ratio) + frame.reference * ratio
                    )
            fields += list(blended)
            frame = pd.concat([frame, pd.DataFrame(blended, index=frame.index)], axis=1)
            if policy is not None:
                frame["selected"] = frame[policy["best"]]
                frame["selected_decomposition"] = frame[policy["decomposition"]]
                frame["selected_wape"] = frame[policy["best_wape"]]
                if policy["best_hurdle"] is not None:
                    frame["selected_hurdle"] = frame[policy["best_hurdle"]]
                if held_products:
                    held_snapshot = monthly_snapshot(rows, held, month, distribution)
                    estimates = predictions(
                        training,
                        held_snapshot,
                        held,
                        device,
                        distribution=distribution,
                        counts=counts,
                    )
                    transfer.append(
                        pd.DataFrame(
                            {
                                "month": label,
                                "product": held,
                                "actual": held_snapshot["actual"],
                                "selected_hurdle": estimates[policy["best_hurdle"]],
                            }
                        )
                    )
            results.append(frame)
            if label == VALIDATION_END:
                validation = pd.concat(results, ignore_index=True)
                policy = freeze(validation, fields)
                write(output / "frozen_selection.json", policy)
                print(
                    "Frozen candidates:",
                    policy["best"],
                    policy["decomposition"],
                    flush=True,
                )
            print("Finished", label, flush=True)
        historical.append(snapshot)
    full = pd.concat(results, ignore_index=True)
    full.to_csv(output / "predictions.csv", index=False)
    control = full.loc[full.month > VALIDATION_END]
    fields += ["selected", "selected_decomposition", "selected_wape"]
    if counts:
        fields.append("selected_hurdle")
    result = {
        "device": device,
        "rolling_training": rolling,
        "distribution": distribution,
        "count_forecasts": counts,
        "held_products": len(held),
        "target_wape": 30,
        "primary_products": len(products),
        "control_months": sorted(control.month.unique()),
        "selection": {
            key: policy[key]
            for key in ("best", "decomposition", "best_wape", "best_hurdle")
        },
        "historical_control": {name: full_metrics(control, name) for name in fields},
        "by_month": {
            label: {
                name: full_metrics(group, name)
                for name in (
                    "reference",
                    "selected",
                    "selected_decomposition",
                    "selected_wape",
                )
            }
            for label, group in control.groupby("month")
        },
    }
    if transfer:
        held_frame = pd.concat(transfer, ignore_index=True)
        held_frame.to_csv(output / "held_product_predictions.csv", index=False)
        result["held_product_control"] = full_metrics(held_frame, "selected_hurdle")
    write(output / "results.json", result)
    print(json.dumps({key: result[key] for key in ("selection", "by_month")}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("data/raw/olist"))
    parser.add_argument("--previous", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    parser.add_argument("--distribution", action="store_true")
    parser.add_argument("--rolling", action="store_true")
    parser.add_argument("--counts", action="store_true")
    parser.add_argument("--held-products", action="store_true")
    benchmark(**vars(parser.parse_args()))
