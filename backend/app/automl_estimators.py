"""AutoML._fit ve synthetic.compare için 12 aylık tahminler. y, kesim ayı dahil sıralı geçmiş."""

import calendar
from statistics import fmean, median

from app.forecasting.extra_trees import SEED as SEED
from app.forecasting.extra_trees import STEPS, forecast_extra_trees
from app.model_series import indexed_month, month_index


def slope(y):
    """Eşit aralıklı aylarda en küçük kareler doğrusunun eğimi. n ay, i sıfır tabanlı ay sırası."""
    n = len(y)
    if n < 2:
        return 0
    return sum((2 * i - n + 1) * v for i, v in enumerate(y)) * 6 / (n * (n * n - 1))


def _smooth(y, alpha, beta=0):
    # SES için beta=0 eğilimi sıfırda tutar. Holt son düzey değişimini beta ile harmanlar.
    # Büyük alpha yeni aya daha çok ağırlık verir, gürültüye duyarlılığı da artırır.
    level, trend = y[0], 0
    for v in y[1:]:
        last = level
        level = alpha * v + (1 - alpha) * (last + trend)
        trend = beta * (level - last) + (1 - beta) * trend
    return level, trend


def _intermittent(y, name):
    """Kesikli talepte miktar ve sıklığı ayır. Sıfır ay, satış miktarı ortalamasını düşürmez.
    SBA (Syntetos–Boylan) = 0,9 × miktar / aralık. Uzun sessizlikte sabit kalır.
    TSB (Teunter–Syntetos–Babai) = miktar × olasılık. Satışsız her ay olasılık 0,8 ile çarpılır.
    İkisinde de yeni bilginin ağırlığı 0,2. Düzenli trendi doğrudan modellemezler.
    """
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


def _nested(y, name):
    """En fazla üç iç yılın mutlak hatasını topla. Dış doğrulama yılı burada görünmez.
    adaptive_median mevsim ve medyanı, tuned_ses beş alfa değerini yarıştırır.
    Eşitlikte ilk yol kazanır. Ensemble üç yolu 1/(1+hata) ile ağırlıklandırır.
    Az sayıda yıl varsa seçim tek bir sıra dışı yıla duyarlıdır.
    """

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


def forecast_smoothed(history: list[int], method: str, alpha: float) -> list[float]:
    """SES düzeyi sabit tutar, Holt eğilimi günceller, Theta genel eğimin yarısını kullanır."""
    level, trend = _smooth(history, alpha, 0.1 if method == "holt" else 0)
    if method == "theta":
        # Sabit alfa ile mevsimsiz, toplamsal Theta. Düzeltme SES'in eğilimdeki gecikmesini
        # hesaba katar.
        trend = 0.5 * slope(history)
        level += trend * ((1 - (1 - alpha) ** len(history)) / alpha - 1)
    return [level + horizon * trend for horizon in STEPS]


def estimate(name: str, y: list[int], end: str, params: dict) -> list[int]:
    """Ortak son adımda her tahmini en yakın tam birime yuvarla ve negatifleri sıfırla."""
    last = y[-12:]
    if name == "naive":
        # Son satış sabit kalır. Ani değişime hızlı uyum sağlar, tek aykırı ay bütün yılı etkiler.
        path = [y[-1]] * 12
    elif name == "seasonal_naive":
        # Geçen yılın aynı ayı. Yıllık döngü için referans, seviye değişimini kaçırır.
        path = last
    elif name == "median_12":
        # Son yıl medyanı uç değerlere dayanır. Sıfırlar baskınsa talebi kaçırabilir.
        path = [median(last)] * 12
    elif name == "moving_average":
        # Son üç ayın eşit ortalaması kısa dalgalanmaları azaltır, dönüşleri gecikmeli izler.
        path = [fmean(y[-3:])] * 12
    elif name == "half_mean_3":
        # Projeye özgü düşük talep adayı. Önce ortalamayı yuvarla, sonra yarıya indir.
        path = [round(fmean(y[-3:])) / 2] * 12
    elif name == "weighted_average":
        # En eskiden yeniye (1,2,3)/6 ile yakın aya duyarlılığı artır.
        path = [fmean(y[-3:], [1, 2, 3])] * 12
    elif name == "drift":
        # İlk ve son ay arasındaki ortalama artışı h ay uzat. Uç noktalar belirleyicidir.
        path = [y[-1] + h * (y[-1] - y[0]) / (len(y) - 1) for h in STEPS]
    elif name in ("ses", "holt", "theta"):
        path = forecast_smoothed(y, name, params.get("alpha", 0.3))
    elif name in ("sba", "tsb"):
        path = [_intermittent(y, name)] * 12
    elif name == "hurdle":
        # Son yıl satış sıklığı × pozitif medyan. İki ayrı öğrenilmiş regresyon kullanmaz.
        positive = [v for v in last if v]
        path = [len(positive) / 12 * median(positive) if positive else 0] * 12
    elif name == "calendar":
        # Günlük medyan hız × hedef ayın gün sayısı. Ay uzunluğu etkisini ayırır.

        def days(i):
            year, month = map(int, indexed_month(i).split("-"))
            return calendar.monthrange(year, month)[1]

        cutoff = month_index(end)
        rate = median(v / days(cutoff + h - 12) for h, v in enumerate(last, 1))
        path = [rate * days(cutoff + h) for h in STEPS]
    elif name == "half_seasonal_median":
        # Mevsimsel değeri yıl medyanına yarı yarıya yaklaştır, sıra dışı zirveleri bastır.
        path = [(v + median(last)) / 2 for v in last]
    elif name in ("ensemble", "adaptive_median", "tuned_ses"):
        path = _nested(y, name)
    elif name == "extra_trees":
        path = forecast_extra_trees(y)
    else:
        raise ValueError("Bilinmeyen algoritma")
    return [max(0, round(v)) for v in path]
