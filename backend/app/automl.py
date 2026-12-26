# automl_store tek bir ciro serisini verir. Adayların geçmiş performansını karşılaştırır ve
# seçilen 12 aylık yolu saklar.
"""AutoML v1 for a single complete revenue series. No external or future covariates."""

import json
import math
import tracemalloc
from dataclasses import asdict, dataclass
from statistics import correlation, fmean, median, pstdev
from time import perf_counter

from app.automl_estimators import SEED, estimate, slope
from app.baselines import metrics
from app.model_series import month_index

VERSION = "automl-v1"
BASE = "seasonal_naive"
SCOPES = ("company", "country", "customer", "product")
LIMITS = {"quick": 3, "auto": 5, "full": 8, "manual": 5}
NAMES = {
    "naive": "Son değer",
    BASE: "Mevsimsel naif",
    "median_12": "12 aylık medyan",
    "moving_average": "3 aylık ortalama",
    "weighted_average": "Ağırlıklı ortalama",
    "half_seasonal_median": "Mevsimsel ve medyan karışımı",
    "drift": "Doğrusal sürüklenme",
    "ses": "Üstel düzeltme",
    "holt": "Holt",
    "theta": "Theta",
    "sba": "Kesikli talep · SBA",
    "tsb": "Kesikli talep · TSB",
    "hurdle": "Satış olasılığı × pozitif medyan",
    "calendar": "Takvim günü düzeltmesi",
    "adaptive_median": "Uyarlamalı medyan",
    "ensemble": "Doğrulama ağırlıklı karışım",
    "tuned_ses": "Ayarlanmış üstel düzeltme",
    "extra_trees": "Extra Trees",
    "quantity_price": "Mevsimsel adet × geçmiş birim fiyat",
    "half_mean_3": "Yakın dönem · üç aylık ortalamanın yarısı",
}
IDS = tuple(NAMES)
LONG = {"adaptive_median", "ensemble", "tuned_ses", "extra_trees"}
DEFAULTS = {
    "ses": {"alpha": 0.3},
    "holt": {"alpha": 0.3, "beta": 0.1},
    "theta": {"alpha": 0.3},
    "sba": {"alpha": 0.2},
    "tsb": {"alpha": 0.2, "beta": 0.2},
    "extra_trees": {"trees": 24, "max_depth": 4, "max_features": 4, "min_leaf": 2},
    "moving_average": {"window": 3},
    "weighted_average": {"weights": [1, 2, 3]},
    "tuned_ses": {"grid": [0.1, 0.3, 0.5, 0.7, 0.9]},
    "ensemble": {"weight": "inverse_one_plus_absolute_error", "inner_windows": 3},
    "half_mean_3": {"window": 3, "scale": 0.5},
    "half_seasonal_median": {"seasonal_weight": 0.5},
}


@dataclass(frozen=True)
class AutoModel:
    """Compiled predictor for a single fixed origin. New observations require refitting."""

    algorithm: str
    fit_start: str
    fit_end: str
    path: list[int]
    params: dict
    version: str = VERSION

    def forecast(self, horizon):
        if not 1 <= horizon <= 12:
            raise ValueError("AutoML ufku en fazla 12 aydır")
        return self.path[:horizon]

    def save(self, path):
        path.write_text(json.dumps(asdict(self), sort_keys=True, allow_nan=False), encoding="utf-8")

    @classmethod
    def decode(cls, payload):
        m = cls(**json.loads(payload))
        if (
            m.version != VERSION
            or m.algorithm not in IDS
            or month_index(m.fit_end) - month_index(m.fit_start) + 1
            < (24 if m.algorithm in LONG else 12)
            or len(m.path) != 12
            or any(type(v) is not int or v < 0 for v in m.path)
        ):
            raise ValueError("Geçersiz AutoML kaydı")
        _validate_params(m.algorithm, m.params)
        return m


def _validate_params(algorithm, params):
    if (
        not isinstance(params, dict)
        or params
        and (
            algorithm != "ses"
            or set(params) != {"alpha"}
            or type(params["alpha"]) not in (int, float)
            or not 0.1 <= params["alpha"] <= 0.9
        )
    ):
        raise ValueError("Yalnızca SES için 0,1–0,9 arasında alpha seçilebilir")


# En yeni aydan geriye doğru ilk boşlukta dur. Eksik ayları sıfır satışla doldurma.
def _prefix(series):
    months = []
    for m in sorted(series, reverse=True):
        if series[m] is None or months and month_index(months[-1]) - month_index(m) != 1:
            break
        months.append(m)
    months.reverse()
    y = [series[m] for m in months]
    if any(type(v) is not int or v < 0 for v in y):
        raise ValueError("Negatif veya geçersiz ciro")
    return months, y


# Kesim indisi ilk hedef aydır. 36 ay ve üstünde son yılı denetim için ayır, mod sınırı kadar
# yıllık kesit seç.
def _cuts(n, mode):
    if n >= 36:
        n -= 12  # Son yıl geçmişe dönük denetim içindir. Nihai eğitimde yeniden kullanılır.
    minimum = 24 if n >= 60 else 12
    return list(range(n - 12, minimum - 1, -12))[: LIMITS[mode]][::-1]


# Aday uygunluğunu ilk eğitim kesitinde belirle. Sonraki hedefler seçime bilgi sızdırmamalı.
def inspect_series(series, scope, mode="auto", quantities=None):
    if mode not in LIMITS or scope not in SCOPES:
        raise ValueError("Geçersiz AutoML kapsamı veya modu")
    months, y = _prefix(series)
    n = len(y)
    cuts = _cuts(n, mode)
    # Profil tüm seriyi özetleyebilir. Uygunluk için ilk eğitim penceresini ayrıca kes.
    train = y[: cuts[0]] if cuts else y
    sparse_train = train.count(0) >= 0.2 * len(train)
    positive = [v for v in y if v]
    cv = pstdev(y) / fmean(y) if positive else None
    season = None
    if n >= 24 and len(set(y[12:])) > 1 and len(set(y[:-12])) > 1:
        season = correlation(y[12:], y[:-12])
    center = median(y) if y else 0
    mad = median(abs(v - center) for v in y) if y else 0
    warnings = []
    if n < len(series):
        warnings.append("Dönem boşluğu nedeniyle yalnız son kesintisiz seri kullanıldı.")
    if n < 12:
        warnings.append("Eğitim için en az 12 ardışık tam ay gerekli.")
    if len(cuts) < 3:
        warnings.append("Terfi için en az üç örtüşmeyen 12 aylık doğrulama gerekli.")
    inactive = next((i for i, v in enumerate(reversed(y)) if v), n)
    if inactive >= 3:
        warnings.append("Son üç ayda satış yok. Satıştan kalkma riski incelenmeli.")
    if cv is not None and cv > 1:
        warnings.append("Yüksek oynaklık tahmin güvenini azaltabilir.")
    profile = dict(
        start=months[0] if n else None,
        end=months[-1] if n else None,
        months=n,
        zero_percent=100 * y.count(0) / n if n else 0,
        adi=n / len(positive) if positive else None,
        cv2=(pstdev(positive) / fmean(positive)) ** 2 if positive else None,
        trend=slope(y) / 10000 if n > 1 else None,
        seasonality=season,
        volatility=cv,
        warnings=warnings,
        outliers=sum(abs(v - center) > 4.4478 * mad for v in y) if mad else 0,
        inactive_months=inactive,
        sparse=y.count(0) >= 0.2 * n if n else False,
    )
    registry = []
    for key, name in NAMES.items():
        minimum = 24 if key in LONG else 12
        reason = ""
        if len(train) < minimum:
            reason = f"İlk eğitim kesitinde {minimum} tam ay gerekli."
        elif key == "quantity_price" and (scope != "product" or quantities is None):
            reason = "Ürün düzeyinde adet ve ciro geçmişi gerekli."
        elif key == "half_mean_3" and scope != "product":
            reason = "Yakın dönem düzeltmesi yalnız ürün serileri içindir."
        elif key in {"tsb", "sba", "hurdle", "half_mean_3"} and not sparse_train:
            reason = "İlk eğitim kesitinde sıfır satış oranı %20 altında."
        elif mode == "quick" and key not in IDS[:6]:
            reason = "Hızlı modun dışında."
        elif mode == "auto" and key == "tuned_ses":
            reason = "Parametre taraması kapsamlı modda."
        registry.append(
            dict(
                id=key,
                name=name,
                enabled=not reason,
                reason=reason,
                min_history=minimum,
                cost="orta" if key in LONG else "düşük",
                version=VERSION,
                scopes=["product"] if key in ("quantity_price", "half_mean_3") else list(SCOPES),
                target="revenue",
                frequency="monthly",
                features=["revenue"]
                + (
                    ["month"]
                    if key == "calendar"
                    else ["quantity"]
                    if key == "quantity_price"
                    else []
                ),
                optional_features=[],
                device="CPU",
                inference_cost="düşük",
                horizon=12,
                uncertainty=False,
                empirical_band=len(cuts) >= 5,
                defaults=DEFAULTS.get(key, {}),
                academic_status="validation_only",
                production="gated",
            )
        )
    return dict(profile=profile, registry=registry)


# Adet × fiyat için geçen yılın adetleri ile sıfır olmayan ayların medyan birim fiyatını kullan.
# Diğer adaylar ortak hesaplayıcıya gider.
def _fit(key, months, y, params, quantities):
    if len(months) != len(y):
        raise ValueError("Geçersiz zaman kesiti")
    if key == "quantity_price":
        # İleri aylarda gerçekleşecek fiyat ve adetlere erişim yok.
        counts = [quantities[m] for m in months[-12:]]
        prices = [value / q for value, q in zip(y[-12:], counts, strict=True) if q]
        price = median(prices) if prices else 0
        path = [round(q * price) for q in counts]
    else:
        path = estimate(key, y, months[-1], params)
    return AutoModel(key, months[0], months[-1], path, params)


def _money(values):
    return [v / 10000 for v in values]


# Her kesitte yalnızca önceki ayları eğitime ver. Sonraki 12 gerçek değeri tahminle eşleştir,
# ölçekli hatayı eğitim farklarından türet.
# BÖLÜM | MODEL BAŞARISI
# Geçmişi farklı tarihlerde keserek adayın tahminlerini gerçekleşen değerlerle karşılaştırır.
def _evaluate(key, months, y, cuts, params, quantities):
    start = perf_counter()
    actual, predicted, folds, scaled, squared = [], [], [], [], []
    predict_time = 0
    for cut in cuts:
        train = y[:cut]
        model = _fit(key, months[:cut], train, params, quantities)
        actual_year = y[cut : cut + 12]
        prediction_start = perf_counter()
        predicted_year = model.forecast(12)
        predict_time += perf_counter() - prediction_start
        fold_metrics = metrics(actual_year, predicted_year)
        folds.append(
            dict(
                origin=model.fit_end,
                metrics=fold_metrics,
                wape_percent=fold_metrics["wape_percent"],
                actual=_money(actual_year),
                predicted=_money(predicted_year),
            )
        )
        actual.extend(actual_year)
        predicted.extend(predicted_year)
        diffs = [abs(v - u) for v, u in zip(train[1:], train[:-1], strict=True)]
        if sum(diffs):
            scale = fmean(diffs)
            scale2 = fmean(v * v for v in diffs)
            for v, u in zip(actual_year, predicted_year, strict=True):
                scaled.append(abs(v - u) / scale)
                squared.append((v - u) ** 2 / scale2)
    m = metrics(actual, predicted) if actual else {}
    horizon = []
    if actual:
        errors = [p - a for p, a in zip(predicted, actual, strict=True)]
        horizon = [fmean(abs(v) for v in errors[i::12]) / 10000 for i in range(12)]
        w = [f["wape_percent"] for f in folds if f["wape_percent"] is not None]
        m.update(
            mase=fmean(scaled) if len(scaled) == len(actual) else None,
            rmsse=math.sqrt(fmean(squared)) if len(squared) == len(actual) else None,
            abs_bias_percent=abs(m["bias_percent"]) if m["bias_percent"] is not None else None,
            median_error=median(errors) / 10000,
            mean_wape_percent=fmean(w) if w else None,
            worst_wape_percent=max(w, default=None),
            std_wape_percent=pstdev(w) if len(w) > 1 else None,
            success_rate_percent=100 * sum(v <= 30 for v in w) / len(cuts),
        )
    return dict(
        status="success",
        metrics=m,
        folds=folds,
        horizon_mae=horizon,
        reasons=[],
        seconds=perf_counter() - start,
        prediction_seconds=predict_time,
    )


# Boş liste terfiye uygunluk anlamına gelir. Tek bir hata eşiği yerine kararlılık ve referans
# kazanımı birlikte aranır.
# BÖLÜM | MODEL SEÇİMİ
# Hata oranlarının ve dönemler arası değişimin kabul koşullarını kontrol eder.
def _gate(result, benchmarks):
    m = result["metrics"]
    reasons = []
    if len(result["folds"]) < 3:
        reasons.append("Üç doğrulama başlangıcı yok.")
    if not m or any(f["wape_percent"] is None for f in result["folds"]):
        return reasons + ["WAPE hesaplanamıyor."]
    if max(m["wape_percent"], m["mean_wape_percent"]) > 30:
        reasons.append("WAPE %30 üzerinde.")
    if m["abs_bias_percent"] > 10:
        reasons.append("Mutlak yanlılık %10 üzerinde.")
    if m["success_rate_percent"] < 80:
        reasons.append("Başarılı dönem oranı %80 altında.")
    if (m["std_wape_percent"] or 0) > 10:
        reasons.append("WAPE standart sapması 10 puanı aşıyor.")
    for key, b in benchmarks.items():
        if not b["mae_gbp"] or m["mae_gbp"] > 0.95 * b["mae_gbp"]:
            reasons.append(f"{NAMES[key]} karşısında %5 MAE kazancı yok.")
        if m["rmse_gbp"] > b["rmse_gbp"]:
            reasons.append(f"RMSE arttı ({NAMES[key]}).")
    return reasons


def _error_band(model, folds):
    """Descriptive historical residual range, without a coverage guarantee."""
    if len(folds) < 5:
        return None
    point = _money(model.forecast(12))
    lower, upper = [], []
    for h, value in enumerate(point):
        residuals = [f["actual"][h] - f["predicted"][h] for f in folds]
        lower.append(max(0, value + min(0, *residuals)))
        upper.append(value + max(0, *residuals))
    return dict(point=point, lower=lower, upper=upper, origins=len(folds))


# BÖLÜM | MODEL KARŞILAŞTIRMA
# Adayları sıralar. En düşük hatalı aday ile önerilen model farklı olabilir.
def rank_candidates(results: dict, benchmarks: set[str]) -> tuple[str | None, str | None]:
    """En düşük WAPE ile güvenilirlik koşullarını da geçen en düşük WAPE'yi ayrı döndür.

    Başarısız adayları ele. Başarılı her adayın ret gerekçeleri arayüzde gösterilmek için saklanır.
    """
    eligible = []
    scored = []
    for key, result in results.items():
        if result["status"] != "success":
            continue
        result["reasons"] = _gate(result, {k: results[k]["metrics"] for k in sorted(benchmarks)})
        if result["metrics"].get("wape_percent") is not None:
            scored.append(key)
        if not result["reasons"]:
            eligible.append(key)

    def score(key):
        return results[key]["metrics"]["wape_percent"]

    winner = min(scored, key=score, default=None)
    recommended = min(eligible, key=score, default=None)
    return winner, recommended


# Önce uygun adayları bul, aynı kesitlerde ölç, ardından seçilen yöntemi bütün geçmişte yeniden
# eğit. Manuel seçim deneysel kalır.
# BÖLÜM | MODEL SEÇİMİ
# Adayların değerlendirilmesini ve rank_candidates ile sıralanmasını yönetir.
def run(
    series,
    scope,
    mode="auto",
    algorithm=None,
    params=None,
    progress=None,
    checkpoints=None,
    reference=None,
    quantities=None,
):
    report = inspect_series(series, scope, mode, quantities)
    months, y = _prefix(series)
    if len(months) < 12:
        raise ValueError("En az 12 ardışık tam ay gerekli")
    legacy = reference is None and scope == "company" and mode != "manual" and len(y) == 24
    reference = reference or BASE
    benchmarks = {BASE, reference}
    enabled = [entry["id"] for entry in report["registry"] if entry["enabled"]]
    cuts = _cuts(len(y), mode)
    if reference not in enabled:
        entry = next((item for item in report["registry"] if item["id"] == reference), None)
        if not entry or (cuts[0] if cuts else len(y)) < entry["min_history"]:
            raise ValueError("Referans bu veriyle değerlendirilemiyor")
        entry.update(enabled=True, reason="", incumbent=True)
        enabled.append(reference)
    if mode == "manual":
        if algorithm not in enabled:
            raise ValueError("Seçilen model bu seriyle uyumsuz")
        enabled = [key for key in enabled if key in benchmarks or key == algorithm]
    elif algorithm is not None:
        raise ValueError("Algoritma yalnız manuel modda seçilebilir")
    if params is None:
        params = {}
    _validate_params(algorithm, params)
    results = {}
    for key in enabled:
        if checkpoints and key in checkpoints and checkpoints[key]["status"] == "success":
            results[key] = checkpoints[key]
            continue
        options = params if key == algorithm else {}
        own_trace = not tracemalloc.is_tracing()
        if own_trace:
            tracemalloc.start()
        start = perf_counter()
        try:
            result = _evaluate(key, months, y, cuts, options, quantities)
            if not cuts:
                _fit(key, months, y, options, quantities)
            result.update(
                seconds=perf_counter() - start,
                peak_python_bytes=tracemalloc.get_traced_memory()[1] if own_trace else None,
            )
        except Exception as exc:
            result = dict(
                status="failed",
                metrics={},
                folds=[],
                horizon_mae=[],
                reasons=[type(exc).__name__],
                seconds=perf_counter() - start,
            )
        finally:
            if own_trace:
                tracemalloc.stop()
        results[key] = result
        if progress:
            progress(key, result)
    if any(results[k]["status"] != "success" for k in benchmarks):
        raise ValueError("Referans eğitimi başarısız")
    winner, recommended = rank_candidates(results, benchmarks)
    if legacy and results["naive"]["status"] == "success":
        # Reproduce v1 only as fallback. Twelve-month candidate scores remain unchanged.
        seasonal_error = sum(abs(y[i] - y[i + 12]) for i in range(6))
        naive_error = sum(abs(y[11] - y[i + 12]) for i in range(6))
        reference = "naive" if naive_error < seasonal_error else BASE
    # Manuel tercih öncelikli. Güvenilir aday yoksa referansa geri dön.
    selected = algorithm or recommended or reference
    if results[selected]["status"] != "success":
        raise ValueError("Seçilen aday eğitilemedi")
    if algorithm:
        reason = "Manuel seçim deneysel olarak kaydedildi."
    elif recommended:
        reason = "Tüm güvenilirlik eşiklerini geçen adaylar içinde en düşük toplam WAPE."
    elif legacy and results["naive"]["status"] == "success":
        reason = "Terfi için geçmiş yetersiz. Şirket için v1 ilk altı ay MAE seçimi korundu."
    else:
        reason = "Terfi koşullarını geçen aday yok. Referans korunuyor."
    audit = None
    if len(y) >= 36:
        audit = _evaluate(selected, months, y, [len(y) - 12], params, quantities)
        audit.update(algorithm=selected, independent=False)
    start = perf_counter()
    model = _fit(selected, months, y, params, quantities)
    report.update(
        audit=audit,
        uncertainty=_error_band(model, results[selected]["folds"]),
        results=results,
        winner=winner,
        recommended=recommended,
        selected=selected,
        reason=reason,
        production=bool(recommended and not algorithm),
        origins=[months[k - 1] for k in cuts],
        reference=reference,
        version=VERSION,
        seed=SEED,
        hyperparameters={**DEFAULTS.get(selected, {}), **params},
        features=next(r["features"] for r in report["registry"] if r["id"] == selected),
        params=params,
        test="no_independent_test",
        refit_seconds=perf_counter() - start,
    )
    return model, report
