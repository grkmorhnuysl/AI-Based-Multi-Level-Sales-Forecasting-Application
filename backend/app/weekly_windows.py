"""Train on overlapping four-week targets that end before the forecast month."""

from datetime import date

import numpy as np
import xgboost as xgb


class WeeklyWindows:
    def __init__(self, daily, entities, start, end):
        self.start = date.fromisoformat(start + "-01").toordinal()
        size = date.fromisoformat(end + "-01").toordinal() - self.start
        amounts = np.zeros((len(entities), size))
        for index, entity in enumerate(entities):
            days, cumulative = daily[entity]
            offsets = np.array(days) - self.start
            valid = (offsets >= 0) & (offsets < size)
            amounts[index, offsets[valid]] = np.diff(cumulative)[valid]
        self.revenue = self.prefix(amounts)
        self.count = self.prefix(amounts > 0)

    @staticmethod
    def prefix(values):
        return np.pad(values.cumsum(axis=1), ((0, 0), (1, 0)))

    def features(self, boundary):
        totals = (
            self.revenue[:, boundary, None]
            - self.revenue[:, boundary - np.array([7, 14, 28, 56, 84])]
        )
        counts = (
            self.count[:, boundary, None] - self.count[:, boundary - np.array([7, 14, 28, 56, 84])]
        )
        scale = np.maximum(10000, totals[:, -1] / 3)
        annual_start = boundary - 364
        prior = (
            (self.revenue[:, annual_start + 28] - self.revenue[:, annual_start]) / scale
            if annual_start >= 0
            else np.full(len(scale), np.nan)
        )
        return np.column_stack(
            [totals / scale[:, None], counts, np.log1p(scale / 10000), prior]
        ), scale

    def predict(self, month, days):
        boundary = date.fromisoformat(month + "-01").toordinal() - self.start
        examples, labels, weights = [], [], []
        for day in range(84, boundary - 28 + 1, 7):
            features, scale = self.features(day)
            target = self.revenue[:, day + 28] - self.revenue[:, day]
            examples.append(features)
            labels.append(np.log1p(target / scale))
            weights.append(scale / 10000)
        fit = xgb.DMatrix(
            np.concatenate(examples),
            label=np.concatenate(labels),
            weight=np.concatenate(weights),
            nthread=1,
        )
        model = xgb.train(
            dict(
                objective="reg:squarederror",
                tree_method="hist",
                seed=42,
                nthread=1,
                eta=0.08,
                max_depth=4,
            ),
            fit,
            num_boost_round=100,
        )
        inputs, scale = self.features(boundary)
        pred = np.expm1(model.predict(xgb.DMatrix(inputs, nthread=1))) * scale * days / 28
        return np.maximum(0, np.rint(pred))[:, None]
