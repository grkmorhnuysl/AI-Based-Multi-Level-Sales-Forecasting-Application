# Günlük satış sinyalleriyle bir aylık ciro tahmini

Kasım 2010'da sabitlenen 2.403 ürün ve 395 müşteri serisi kullanıldı.
Her tahmin ayında model yalnız önceki gerçekleşmelerle yeniden fit edildi.
Aday ve varsa düzeltme çarpanı Aralık 2010–Şubat 2011 WAPE'siyle seçildi.
Mart–Mayıs 2011 keşif kontrolüdür ve F09 bağımsız testi bu deneyde açılmadı.

Günlük model, son satıştan bu yana geçen günleri ve önceki 7, 14, 28 ve
56 günde satış yapılan gün sayısıyla ciroyu kullandı. Bir XGBoost adayı
medyan cirosunu, iki aşamalı aday satış olasılığı ve pozitif tutarı ayrı
öğrendi. Çarpan yalnız ilk üç ayda öğrenildi.
[XGBoost quantile regression](https://xgboost.readthedocs.io/en/release_2.0.0/python/examples/quantile_regression.html)

| Kapsam | Önceki kısa ufuk adayı WAPE | İlk üç ayda seçilen yeni aday | Kontrol WAPE | Toplam ciro sapması |
| --- | ---: | --- | ---: | ---: |
| Ürün | %64,76 | Kalibre edilmiş, satış olasılığı eşikli iki aşamalı model | %51,65 | −%32,43 |
| Müşteri | %71,32 | Kalibre edilmiş 12 aylık medyan | %67,18 | −%15,03 |

Kalibrasyonsuz iki aşamalı ürün modeli kontrol döneminde %50,13 verdi.
İlk üç ayın seçimi kalibre edilmiş aday olduğu için bu sayı seçilmiş
adayın sonucu olarak kullanılmadı. Düşük tahmin eğilimi ve yüksek tekil
WAPE nedeniyle canlı model seçimi güncellenmedi. Toplam satır sayısı
ürün için 7.209, müşteri için 1.185'tir.

```powershell
uv run --project backend --locked --extra forecasting python -m app.recency_revenue data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json artifacts/evaluations/recency-revenue-daily.json
```
