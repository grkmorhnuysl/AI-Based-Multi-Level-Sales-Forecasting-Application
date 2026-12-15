"""Fixed-origin monthly estimators. Only the prefix up to and including cutoff is accepted."""

import calendar
import random
from statistics import fmean, median

from app.model_series import indexed_month, month_index

SEED = 42
STEPS = range(1, 13)


def slope(y):
    n = len(y)
    if n < 2:
        return 0
    return sum((2 * i - n + 1) * v for i, v in enumerate(y)) * 6 / (n * (n * n - 1))


def _smooth(y, alpha, beta=0):
    level, trend = y[0], 0
    for v in y[1:]:
        last = level
        level = alpha * v + (1 - alpha) * (last + trend)
        trend = beta * (level - last) + (1 - beta) * trend
    return level, trend


def _intermittent(y, name):
    """SBA corrects Croston's ratio. TSB updates occurrence even during inactivity."""
    first = next((i for i, v in enumerate(y) if v), None)
    if first is None:
        return 0
    size, gap, prob, age = y[first], first + 1, 1 / (first + 1), 0
    for v in y[first + 1 :]:
        age += 1
        prob = 0.8 * prob + 0.2 * bool(v)
        if v:
            size = 0.8 * size + 0.2 * v
            gap = 0.8 * gap + 0.2 * age
            age = 0
    return size * (prob if name == "tsb" else 0.9 / gap)


def _features(y):
    return y[-1], y[-3], y[-12], fmean(y[-3:]), median(y[-12:]), sum(v > 0 for v in y[-12:])


def _forest(y):
    """Extremely randomized regression trees. Random thresholds, SSE split, recursive rollout."""
    rng = random.Random(SEED)
    samples = [(_features(y[i - 12 : i]), y[i]) for i in range(12, len(y))]

    def grow(rows, depth):
        best, split = float("inf"), None
        if depth and len(rows) >= 5:
            for j in rng.sample(range(6), 4):
                vals = [x[j] for x, _ in rows]
                cut = rng.uniform(min(vals), max(vals))
                left = [(x, z) for x, z in rows if x[j] <= cut]
                right = [(x, z) for x, z in rows if x[j] > cut]
                if min(len(left), len(right)) < 2:
                    continue
                score = -sum(sum(z for x, z in part) ** 2 / len(part) for part in (left, right))
                if score < best:
                    best, split = score, (j, cut, left, right)
        if split is None:
            return fmean(z for x, z in rows)
        j, cut, left, right = split
        return j, cut, grow(left, depth - 1), grow(right, depth - 1)

    def predict(tree, x):
        while isinstance(tree, tuple):
            j, cut, lhs, rhs = tree
            tree = lhs if x[j] <= cut else rhs
        return tree

    trees = [grow(samples, 4) for _ in range(24)]
    history = list(y)
    for _ in STEPS:
        x = _features(history)
        history.append(fmean(predict(t, x) for t in trees))
    return history[-12:]


def _nested(y, name):
    """Inner fixed-origin evaluations, all target windows end within the training prefix."""

    def paths(z):
        if name == "adaptive_median":
            return [z[-12:], [median(z[-12:])] * 12]
        if name == "tuned_ses":
            return [[_smooth(z, a)[0]] * 12 for a in (0.1, 0.3, 0.5, 0.7, 0.9)]
        return [z[-12:], [median(z[-12:])] * 12, [_smooth(z, 0.3)[0]] * 12]

    future = paths(y)
    losses = [0] * len(future)
    for k in range(len(y) - 12, max(11, len(y) - 48), -12):
        for i, path in enumerate(paths(y[:k])):
            losses[i] += sum(abs(a - b) for a, b in zip(y[k : k + 12], path, strict=True))
    if name != "ensemble":
        return future[losses.index(min(losses))]
    weights = [1 / (1 + loss) for loss in losses]
    return [fmean(row, weights) for row in zip(*future, strict=True)]


def estimate(name, y, end, params):
    """Return twelve nonnegative predictions in canonical 1/10000 units."""
    last = y[-12:]
    if name == "naive":
        path = [y[-1]] * 12
    elif name == "seasonal_naive":
        path = last
    elif name == "median_12":
        path = [median(last)] * 12
    elif name == "moving_average":
        path = [fmean(y[-3:])] * 12
    elif name == "half_mean_3":
        path = [round(fmean(y[-3:])) / 2] * 12
    elif name == "weighted_average":
        path = [fmean(y[-3:], [1, 2, 3])] * 12
    elif name == "drift":
        path = [y[-1] + h * (y[-1] - y[0]) / (len(y) - 1) for h in STEPS]
    elif name in ("ses", "holt", "theta"):
        a = params.get("alpha", 0.3)
        level, trend = _smooth(y, a, 0.1 if name == "holt" else 0)
        if name == "theta":
            # Non-seasonal additive Theta with fixed smoothing coefficient.
            trend = 0.5 * slope(y)
            level += trend * ((1 - (1 - a) ** len(y)) / a - 1)
        path = [level + h * trend for h in STEPS]
    elif name in ("sba", "tsb"):
        path = [_intermittent(y, name)] * 12
    elif name == "hurdle":
        positive = [v for v in last if v]
        path = [len(positive) / 12 * median(positive) if positive else 0] * 12
    elif name == "calendar":

        def days(i):
            year, month = map(int, indexed_month(i).split("-"))
            return calendar.monthrange(year, month)[1]

        cutoff = month_index(end)
        rate = median(v / days(cutoff + h - 12) for h, v in enumerate(last, 1))
        path = [rate * days(cutoff + h) for h in STEPS]
    elif name == "half_seasonal_median":
        path = [(v + median(last)) / 2 for v in last]
    elif name in ("ensemble", "adaptive_median", "tuned_ses"):
        path = _nested(y, name)
    elif name == "extra_trees":
        path = _forest(y)
    else:
        raise ValueError("Bilinmeyen algoritma")
    return [max(0, round(v)) for v in path]
