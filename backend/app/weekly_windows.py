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

    def activity_change(self, month):
        """Compare recent activity to each product's own completed trading-day history."""
        boundary = date.fromisoformat(month + "-01").toordinal() - self.start
        activity = np.diff(self.count[:, : boundary + 1], axis=1)
        # Store-wide closures carry no evidence that an individual product stopped selling.
        activity = activity[:, activity.any(axis=0)][:, -120:]
        if activity.shape[1] < 40:
            return np.ones((len(activity), 1)), np.ones((len(activity), 1))
        gap_factor = np.ones(len(activity))
        for i, row in enumerate(activity):
            sales = np.flatnonzero(row)
            if len(sales) < 5:
                continue
            gaps = np.diff(sales)
            quiet_days = len(row) - 1 - sales[-1]
            typical_long_gap = np.quantile(gaps, 0.85)
            gap_factor[i] = 1 / (1 + max(0, quiet_days - typical_long_gap) / (5 + typical_long_gap))
        # Use the preceding days as the prior for the most recent ten trading days.
        past = activity[:, :-10]
        rate = (past.sum(axis=1) + 1) / (past.shape[1] + 2)
        recent_rate = (activity[:, -10:].sum(axis=1) + 14 * rate) / 24
        return gap_factor[:, None], np.clip(recent_rate / rate, 0.5, 2)[:, None]

    def active_day_value_change(self, month):
        """Estimate change in order value on selling days, separately from their frequency."""
        boundary = date.fromisoformat(month + "-01").toordinal() - self.start
        amounts = np.diff(self.revenue[:, max(0, boundary - 140) : boundary + 1], axis=1)
        amounts = amounts[:, amounts.any(axis=0)]
        changes = np.ones(len(amounts))
        for i, row in enumerate(amounts):
            before = row[:-15]
            recent = row[-15:]
            before = before[before > 0]
            recent = recent[recent > 0]
            if len(before) < 5 or len(recent) < 2:
                continue
            normal = np.median(before)
            ratio = np.median(recent) / normal
            weight = len(recent) / (len(recent) + 12)
            changes[i] = np.clip(ratio, 0.4, 2.5) ** weight
        return changes[:, None]

    def rebound_forecast(self, month, days, baseline):
        """Refresh stale levels when sales resume after an unusually long pause."""
        boundary = date.fromisoformat(month + "-01").toordinal() - self.start
        amounts = np.diff(self.revenue[:, max(0, boundary - 180) : boundary + 1], axis=1)
        open_days = amounts.any(axis=0)
        recent_calendar = open_days[-56:]
        expected_days = days * recent_calendar.mean()
        active = amounts[:, open_days]
        prediction = baseline.copy()
        for i, row in enumerate(active):
            dates = np.flatnonzero(row)
            if len(dates) < 6:
                continue
            gaps = np.diff(dates)
            previous = gaps[dates[1:] < len(row) - 14]
            if len(previous) < 3:
                continue
            restart = np.flatnonzero(
                (gaps >= max(10, 3 * np.median(previous))) & (dates[1:] >= len(row) - 14)
            )
            if not len(restart):
                continue
            episode = row[dates[restart[-1] + 1] :]
            positives = episode[episode > 0]
            if len(positives) < 3:
                continue
            rate = np.median(positives) * len(positives) / len(episode)
            weight = min(0.65, len(positives) / (len(positives) + 6))
            prediction[i, 0] = (1 - weight) * baseline[i, 0] + weight * rate * expected_days
        return np.rint(prediction * baseline.sum() / max(1, prediction.sum()))

    def weekday_mix(self, month, days):
        """Estimate calendar exposure from the last twelve observations of each weekday."""
        boundary = date.fromisoformat(month + "-01").toordinal() - self.start
        if boundary < 84 or not 28 <= days <= 31:
            raise ValueError("Expected twelve completed weeks and a calendar month")
        amounts = np.diff(self.revenue[:, boundary - 84 : boundary + 1], axis=1)
        # Each column starts on the target month's first weekday, exactly twelve weeks earlier.
        by_weekday = amounts.reshape(len(amounts), 12, 7)
        clipped = np.minimum(by_weekday, np.quantile(by_weekday, 0.9, axis=1, keepdims=True))
        daily = clipped.mean(axis=1)
        pooled = daily.sum(axis=0)
        pooled = pooled / max(1, pooled.sum())
        support = np.count_nonzero(amounts, axis=1)
        mix = (
            daily / np.maximum(1, daily.sum(axis=1, keepdims=True)) * support[:, None] + 14 * pooled
        ) / (support[:, None] + 14)
        counts = np.bincount(np.arange(days) % 7, minlength=7)
        neutral = mix.sum(axis=1) * days / 7
        return np.divide(mix @ counts, neutral, out=np.ones(len(mix)), where=neutral > 0)[:, None]

    def recent_weekly_level(self, month, days):
        """Estimate the target month's level from eight completed weeks."""
        boundary = date.fromisoformat(month + "-01").toordinal() - self.start
        edges = boundary - 7 * np.arange(8, -1, -1)
        if edges[0] < 0:
            raise ValueError("Eight completed weeks are required")
        weeks = np.diff(self.revenue[:, edges], axis=1)
        # A large one-off order should not set the level for the whole following month.
        limit = np.quantile(weeks, 0.875, axis=1, keepdims=True)
        level = np.average(np.minimum(weeks, limit), axis=1, weights=np.arange(1, 9))
        return np.rint(level * days / 7)[:, None]

    def predict(self, month, days, *, relative=False):
        boundary = date.fromisoformat(month + "-01").toordinal() - self.start
        examples, labels, weights = [], [], []
        for day in range(84, boundary - 28 + 1, 7):
            features, scale = self.features(day)
            target = self.revenue[:, day + 28] - self.revenue[:, day]
            examples.append(features)
            if relative:
                scale = scale * max(1, target.sum()) / scale.sum()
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
