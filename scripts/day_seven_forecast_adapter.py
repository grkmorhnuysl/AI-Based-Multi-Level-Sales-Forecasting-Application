"""Measure what additional forecasts contribute to a matched retail model."""

import argparse
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from day_seven_matched_price import quantity_at_prior_price
from product_month_start_revenue import build_month, load_sales

CATBOOST_LOSSES = {
    "rmse": "RMSE",
    "huber": "Huber:delta=0.4",
    "tweedie": "Tweedie:variance_power=1.4",
    "sqrt": "RMSE",
}


def fit_amount(matrix, future, target, weight, scale, absolute=False):
    objective = "reg:absoluteerror" if absolute else "reg:squarederror"
    label = target if absolute else np.log1p(target)
    model = xgb.train(
        {
            "objective": objective,
            "max_depth": 3,
            "eta": 0.055,
            "nthread": 3,
            "seed": 42,
            "min_child_weight": 300,
        },
        xgb.DMatrix(matrix, label=label, weight=weight, nthread=3),
        105,
    )
    prediction = model.predict(future)
    return np.maximum(0, prediction if absolute else np.expm1(prediction)) * scale


def fit_catboost_amount(
    matrix,
    future,
    target,
    weight,
    scale,
    training_skus=None,
    scoring_skus=None,
    loss="rmse",
):
    from catboost import CatBoostRegressor

    model = CatBoostRegressor(
        loss_function=CATBOOST_LOSSES[loss],
        random_seed=42,
        iterations=180,
        depth=4,
        learning_rate=0.055,
        l2_leaf_reg=8,
        thread_count=3,
        allow_writing_files=False,
        verbose=False,
    )
    categorical = None
    if training_skus is not None:
        matrix = pd.DataFrame(matrix).assign(sku=training_skus)
        future = pd.DataFrame(future).assign(sku=scoring_skus)
        categorical = [matrix.columns.get_loc("sku")]
    if loss == "tweedie":
        label = target
    elif loss == "sqrt":
        label = np.sqrt(target)
    else:
        label = np.log1p(target)
    model.fit(
        matrix,
        label,
        sample_weight=weight / weight.mean(),
        cat_features=categorical,
    )
    prediction = model.predict(future, prediction_type="RawFormulaVal")
    if loss == "tweedie":
        amount = np.exp(prediction)
    elif loss == "sqrt":
        amount = np.maximum(0, prediction) ** 2
    else:
        amount = np.expm1(prediction)
    return np.maximum(0, amount) * scale


def evaluate(
    sales_path,
    source,
    output,
    feature=None,
    numeric_feature=None,
    side_input=None,
    split_label=None,
    omit_anchor_feature=False,
    half_life=None,
    control_feature=None,
    absolute=False,
    catboost=False,
    fixed_price_target=False,
    catboost_sku=False,
    price_days=84,
    catboost_loss="rmse",
):
    if catboost and absolute:
        raise ValueError("Select the loss for CatBoost with --catboost-loss")
    if catboost_loss != "rmse" and not catboost:
        raise ValueError("An alternate CatBoost loss requires --catboost")
    if fixed_price_target and split_label:
        raise ValueError("The fixed-price quantity target already defines the label")
    if price_days <= 0 or (price_days != 84 and not fixed_price_target):
        raise ValueError(
            "An alternate price window requires a fixed-price target and positive length"
        )
    if catboost_sku and not catboost:
        raise ValueError("Categorical product encoding requires CatBoost")
    model_fit = (
        partial(fit_catboost_amount, loss=catboost_loss)
        if catboost
        else partial(fit_amount, absolute=absolute)
    )
    keys = ["month", "product"]
    row = pd.read_csv(source, dtype={"product": str})
    control_feature = control_feature or []
    requested = [*(feature or []), *(numeric_feature or []), *control_feature]
    for path in side_input or []:
        side = pd.read_csv(
            path,
            usecols=lambda name: name in keys or name in requested,
            dtype={"product": str},
        )
        columns = [name for name in side if name not in row]
        if not columns:
            raise ValueError(f"No new requested feature found in {path}")
        row = row.merge(
            side[keys + columns], on=keys, how="left", validate="one_to_one"
        )
        if row[columns].isna().any().any():
            raise ValueError(
                f"Missing features in {path} for one or more evaluation rows"
            )
    row = row.sort_values(keys, ignore_index=True)
    products = row["product"].unique()
    dates = pd.date_range("2009-12-01", pd.Period(row.month.max()).end_time.normalize())
    sales = load_sales(sales_path, products, dates)
    numeric_feature = numeric_feature or []
    provided = feature or [
        name
        for name in row
        if name.startswith("chronos_weekly") and name.endswith("_allocated")
    ]
    if not provided and not numeric_feature and not split_label:
        raise ValueError("Additional forecasts or numeric features are required")
    if split_label and split_label in [*provided, *numeric_feature, *control_feature]:
        raise ValueError("A closed-month label cannot also be a forecast feature")
    if half_life is not None and (not np.isfinite(half_life) or half_life <= 0):
        raise ValueError("Expected a finite positive training half-life")
    history = []
    history_months = []
    predictions = {}
    for month, group in row.groupby("month"):
        if catboost_sku and not np.array_equal(group["product"].to_numpy(), products):
            raise ValueError(
                "Categorical encoding requires a consistent product order in all months"
            )
        issue = dates.get_loc(pd.Timestamp(month + "-01"))
        common, scale, seen, actual = build_month(sales, dates, issue, 7)
        np.testing.assert_allclose(seen, group.observed, atol=1e-4)
        np.testing.assert_allclose(seen + actual, group.actual, atol=1e-4)
        base = group.d4_q0_alloc.to_numpy() - seen
        raw = group[provided].to_numpy() - seen[:, None]
        reference = group.forecast.to_numpy() - seen
        plain = (
            common
            if omit_anchor_feature
            else np.column_stack([common, np.log1p(base / scale)])
        )
        plain = np.column_stack([plain, group[control_feature].to_numpy()])
        x = np.column_stack(
            [plain, np.log1p(raw / scale[:, None]), group[numeric_feature].to_numpy()]
        )
        component = (
            group[split_label].to_numpy() if split_label else np.zeros(len(group))
        )
        if split_label and (
            not np.isfinite(component).all()
            or (component < 0).any()
            or (component > actual + 1e-6).any()
        ):
            raise ValueError(
                "A component label must be part of the realized remaining revenue"
            )
        if not np.isfinite(reference).any() and not omit_anchor_feature:
            raise ValueError("Training-only months require --omit-anchor-feature")
        if (
            np.isfinite(reference).any()
            and not (np.isfinite(reference) & np.isfinite(base)).all()
        ):
            raise ValueError("Forecasts must cover every product in a scoring month")
        if len(history) >= 3 and np.isfinite(reference).all():
            matrix, weight, target, old_component = [
                np.concatenate(parts) for parts in zip(*history, strict=True)
            ]
            if half_life is not None:
                age = pd.Period(month, freq="M").ordinal - np.asarray(history_months)
                factors = np.exp2(-(age - 1) / half_life)
                weight *= np.repeat(factors, [len(part[1]) for part in history])
            if catboost_sku:
                model_fit = partial(
                    fit_catboost_amount,
                    loss=catboost_loss,
                    training_skus=np.tile(products, len(history)),
                    scoring_skus=products,
                )
            for include in (False, True):
                width = x.shape[1] if include or split_label else plain.shape[1]
                future = (
                    x[:, :width] if catboost else xgb.DMatrix(x[:, :width], nthread=3)
                )
                labels = (
                    (np.maximum(0, target - old_component), old_component)
                    if include and split_label
                    else (target,)
                )
                remaining = sum(
                    model_fit(matrix[:, :width], future, label, weight, scale)
                    for label in labels
                )
                remaining *= reference.sum() / remaining.sum()
                for gain in (0.5, 1):
                    key = f"adapter_{include}_g{gain}"
                    predictions.setdefault(key, np.full(len(row), np.nan))[
                        group.index
                    ] = seen + (1 - gain) * base + gain * remaining
            print(month, flush=True)
        target_amount = actual
        if fixed_price_target:
            target_amount = quantity_at_prior_price(
                sales, issue + 7, issue + dates[issue].days_in_month, price_days
            )
        history.append((x, scale, target_amount / scale, component / scale))
        history_months.append(pd.Period(month, freq="M").ordinal)
    selection = row.month.between("2011-03", "2011-05")
    row = row.copy()
    for key, forecast in predictions.items():
        row[key] = forecast
        error = forecast - row.actual
        print(
            key,
            *[
                (
                    100 * error[mask].abs().sum() / row.actual[mask].sum(),
                    100 * error[mask].sum() / row.actual[mask].sum(),
                )
                for mask in (selection, row.month.gt("2011-05"))
            ],
        )
    row.to_csv(output, index=False, mode="x")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sales_path", "source", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument(
        "--feature", action="append", help="Use a local forecast column"
    )
    parser.add_argument(
        "--numeric-feature", action="append", help="Use a measured feature column"
    )
    parser.add_argument(
        "--control-feature",
        action="append",
        help="Use a measured feature in both matched models",
    )
    parser.add_argument(
        "--side-input",
        action="append",
        type=Path,
        help="Read requested columns from a second table",
    )
    parser.add_argument(
        "--split-label",
        help="Train separate models for this past revenue component and the rest",
    )
    parser.add_argument(
        "--omit-anchor-feature",
        action="store_true",
        help="Exclude the baseline forecast from model inputs",
    )
    parser.add_argument(
        "--half-life",
        type=float,
        help="Age in months that halves the weight of closed training examples",
    )
    parser.add_argument(
        "--absolute", action="store_true", help="Fit pound-weighted absolute error"
    )
    parser.add_argument(
        "--catboost", action="store_true", help="Use CatBoost for both matched models"
    )
    parser.add_argument(
        "--fixed-price-target",
        action="store_true",
        help="Learn quantities valued at their price known at the cutoff",
    )
    parser.add_argument(
        "--catboost-sku",
        action="store_true",
        help="Include the SKU as a categorical CatBoost feature",
    )
    parser.add_argument(
        "--price-days",
        type=int,
        default=84,
        help="Lookback window for the fixed-price training target",
    )
    parser.add_argument(
        "--catboost-loss",
        choices=CATBOOST_LOSSES,
        default="rmse",
        help="CatBoost loss function",
    )
    evaluate(**vars(parser.parse_args()))
