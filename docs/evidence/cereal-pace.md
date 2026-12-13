# Gevrek ürünlerinde haftalık satış ve kampanya etkisi

[Önceki karşılaştırma](repeat-gbp.md) · [Deney betiği](../../scripts/cereal_pace.py) · [Testler](../../scripts/test_cereal_pace.py)

**Karar.** Yeni yöntem üç dönemde de referansın WAPE’sini düşürdü. Ayrılmış dönemde %30 sınırı karşılanmadı. Yeni model uygulamaya alınmadı.

[Chicago Booth Dominick’s](https://www.chicagobooth.edu/research/kilts/research-data/dominicks) gevrek kategorisi, USD. 1990–1991 satışlarına göre sabitlenmiş 194 ürünün 12 aylık cirosu her başlangıçta tek seferde tahmin edildi. Kapanış haftası eksikse ilgili ürün-ay ölçülmedi. İki model aynı satırlarda karşılaştırıldı.

| Başlangıç | Ölçülen ürün-ay | Referans WAPE | Aday WAPE | Aday sapması |
|---|---:|---:|---:|---:|
| Ocak 1992 | 2.190 / 2.328 | %33,20 | %33,11 | −%0,62 |
| Ocak 1993 | 1.871 / 2.328 | %33,82 | %31,83 | −%8,83 |
| Ekim 1995 | 1.580 / 2.328 | %45,74 | %42,98 | −%4,62 |

1992 ve 1993 geliştirme dönemleridir. 1993 verisi bu çalışmada ayar seçiminde kullanıldı. Ekim 1995–Eylül 1996 sonuçları yöntem sabitlendikten sonra açıldı. Bu üç dönem artık görülmüştür. Bu deney Online Retail II ürün ve müşteri tahminlerini doğrulamaz.

## Yöntem ve test sınırları

Referans geçmiş aylık cironun hafta başına medyanını gelecek ayın hafta sayısıyla çarpar. Aday son 26 gözlenen haftanın medyanını ve XGBoost tahminini eşit ağırlıkta birleştirir. Model geçmiş ciro, satış işareti (SALE), birim fiyat ve mağaza sayısını kullanır. Son 52 haftadaki gözlenen kampanyalı ciro payının %75’i kadar ek düzeltme yapılır. Pay %35 ile sınırlıdır. Gelecekteki kampanya takvimi kullanılmaz.

284–309. haftalardaki veri boşluğu nedeniyle Ekim 1995 başında hiçbir ürünün kesintisiz 26 haftası yoktu. 147 üründe altı haftalık kısa model, 47 üründe yalnız geçmiş medyan kullanıldı. Kısa model kullanılan ürünlerde ölçülen 1.567 ürün-ayın WAPE’si %42,71 oldu. Diğer grupta yalnız 13 ürün-ay ölçülebildi. Bu nedenle ayrılmış dönem öncelikle eksik geçmişle çalışma performansını gösterir. Ana 26 haftalık yöntemi yeni bir tam dönemle doğrulamak hâlâ gerekiyor.

## Çalıştırma

Proje kökünde, data/raw/dominicks/wcer-csv.zip arşivi ile çalışır.

```powershell
$env:PYTHONPATH='backend;scripts'
backend/.venv/Scripts/python.exe scripts/cereal_pace.py
backend/.venv/Scripts/python.exe -m pytest -q scripts/test_cereal_pace.py scripts/test_repeat_gbp.py scripts/test_hurdle_gbp.py
```

artifacts/evaluations/repeat-gbp/cereal-pace.csv puanları ve cereal-coverage.csv her tahmin yöntemine düşen ürün sayısı ile hata tutarını içerir.
