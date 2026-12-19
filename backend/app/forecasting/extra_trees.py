"""automl_estimators, eğitim kesitini bu modüle verir. Yalnızca geçmiş 12 aydan özellik
    çıkarılır."""

import random
from statistics import fmean, median

SEED = 42
STEPS = range(1, 13)


def _features(y):
    # Son ay, çeyrek ve yıl gecikmeleri ile düzey ve satış sıklığını birlikte kullan.
    return y[-1], y[-3], y[-12], fmean(y[-3:]), median(y[-12:]), sum(v > 0 for v in y[-12:])


def forecast_extra_trees(y):
    """24 ağacın ortalamasını bir sonraki ayın geçmişine ekleyerek bir yıl ilerle.

    AutoML için özel, küçük bir Extra Trees uygulaması. Bütün ağaçlar aynı
    örnekleri görür. Farklılık, düğüm başına rastgele dört özellik ve eşikten
    gelir. Doğrusal olmayan ilişkileri yakalayabilir. Geçmişin dışına taşan
    büyümeyi yaprak ortalamalarıyla sürdürmek zordur.
    """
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
                # Toplam kareler sabit olduğundan SSE için yalnızca -Σ(toplam² / adet) değişir.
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

    # Derinlik 4, yaprakta en az 2 gözlem. Rastgele sayı çekme sırası sonucu etkiler.
    trees = [grow(samples, 4) for _ in range(24)]
    history = list(y)
    for _ in STEPS:
        x = _features(history)
        history.append(fmean(predict(t, x) for t in trees))
    return history[-12:]
