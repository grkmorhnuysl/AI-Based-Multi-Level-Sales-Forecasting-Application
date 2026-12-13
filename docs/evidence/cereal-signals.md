# Kampanya, fiyat ve aktif mağaza verisiyle ürün cirosu

[Önceki mağaza deneyi](cereal-stores.md) · [Kod](../../scripts/cereal_signals.py) · [Testler](../../scripts/test_cereal_signals.py)

Dominick’s gevrek verisi, 194 ürün, USD. 21 başlangıçtan 12 aylık tahmin yapıldı. Ocak 1992–Eylül 1993 başlangıçları örtüşüyor. Gözlenen ürün-aylar tüm yöntemlerde aynı. Önceden görülen pencereler üzerinde çalışıldığı için sonuçlar keşifseldir. GBP için bağımsız doğrulama sağlamaz.

## Karar

Kampanya payı, birim fiyat, fiyat indirimi, ani satış artışı ve aktif mağaza oranını kullanan XGBoost medyan modeli 21 pencerenin yalnızca ikisinde %30 WAPE ve ±%10 sapma sınırını birlikte geçti. Bu sayı önceki kırpılmış ortalama ile aynı. Daha sıkı ±%5 sapma koşuluyla her iki yöntemde de geçen pencere yok. Varsayılan model değiştirilmedi.

| Yöntem | Ortalama WAPE | Ortalama sapma | Ortalama RMSE (USD) |
|---|---:|---:|---:|
| Mağaza bazlı kırpılmış ortalama | %31,74 | −%13,16 | 12.636 |
| XGBoost medyan | %31,58 | −%11,31 | 12.558 |
| XGBoost 60. yüzdelik | %32,13 | −%6,60 | 12.393 |
| İki tahminin ortalaması | %31,75 | −%8,95 | 12.467 |
| Geçmiş toplam ciro düzeltmesi | %34,32 | +%1,08 | 12.238 |

Her başlangıç eşit ağırlıklıdır. Ortalama sapma farklı işaretli hataları gizleyebilir. Kabul koşulu her başlangıçta ayrıca kontrol edilir. Haziran ve Temmuz 1992 başlangıçlarında medyan modelin WAPE değerleri %29,78 ve %29,85, sapmaları −%6,58 ve −%7,44 oldu. Bu iki pencerenin 11 ayı ortaktır.

## Geç dönem karşılaştırması

| Başlangıç | Ufuk | Kapsam | Kırpılmış ortalama WAPE | Medyan WAPE | Medyan sapma |
|---|---|---:|---:|---:|---:|
| Ekim 1995 | 12 ay | %67,87 | %38,31 | %37,08 | −%17,23 |
| Kasım 1996 | 6 ay | %63,75 | %33,39 | %33,19 | −%21,09 |

Ekim 1995’te toplam ciro düzeltmesi sapmayı −%0,68’e indirdi fakat WAPE %42,86 oldu. Düzeltmeyi iki tahmin arasındaki farkın yarısıyla sınırlamak bu dönemde %37,42 WAPE ve −%14,90 sapma verdi. Bu ek deneyler daha önce görülen sonuçlar üzerine yapıldı.

## Yöntem

Her başlangıç için yalnız geçmiş haftalar kullanılır. Son 26 gözlenen haftanın mağaza ve satış istatistikleri ile tahmin ufku ve ayın hafta sayısı modele girer. Hedef, o ayın haftalık satış ortalamasının tahmin tarihinde hesaplanan kırpılmış tabana oranıdır. Eksik hedef ayları eğitimde ve ölçümde dışarıda kalır. 26 hafta takvimde kesintisiz olmak zorunda değildir. Düzeltme yalnız son altı haftası tam olan ürünlerin geçmiş ortalamasını kullanır. Bu ürünler yoksa medyan korunur.

```powershell
$env:PYTHONPATH='backend;scripts'
backend/.venv/Scripts/python.exe scripts/cereal_signals.py
backend/.venv/Scripts/python.exe -m pytest -q scripts/test_cereal_signals.py scripts/test_cereal_stores.py scripts/test_cereal_gap.py scripts/test_cereal_pace.py scripts/test_repeat_gbp.py scripts/test_hurdle_gbp.py
```

Sonuç dosyası artifacts/evaluations/repeat-gbp/cereal-signals.csv. Kaynak data/raw/dominicks/wcer-csv.zip. Tarih kesiminden sonraki tüm alanları değiştiren test, altı tahminin de aynı kaldığını doğruluyor.
