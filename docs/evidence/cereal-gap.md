# Gevrek satışlarında eksik geçmiş deneyi

[Önceki deney](cereal-pace.md) · [Betik](../../scripts/cereal_gap.py) · [Testler](../../scripts/test_cereal_gap.py)

Dominick’s gevrek verisinde önceki 194 ürün sabit tutuldu. Satışlar UPC başına USD cinsinden ölçülüyor. Ölçüm yalnızca tüm haftaları bilinen ürün-aylarda yapılıyor. Bu çalışma GBP tahmininden ayrıdır.

## Yöntem seçimi

Ocak ve Temmuz 1992 ile Ocak ve Temmuz 1993 başlangıçlarında, son altı haftanın hemen öncesindeki 26 takvim haftasını gizledik. Gerçekte zaten eksik haftalar varsa eksik kaldılar. Dört örtüşen 12 aylık pencerede en yüksek mutlak sapması %10 sınırında kalan adaylar arasından ortalama WAPE’si en düşük olanı seçtik. Seçilen recency yönteminde son altı gözlenen haftanın medyanı üçte iki, son on iki gözlenen haftanın medyanı üçte bir ağırlık aldı. Geçmiş dört haftalık kapanmış bloklardan hesaplanan toplam satış düzeltmesinin yarısı uygulandı. Düzeltme ±%10 ile sınırlıydı. Simülasyon ortalaması %33,08 WAPE, en yüksek mutlak sapma %9,97 oldu.

## Sonuçlar

| Başlangıç ve ufuk | Ölçülen satır | Yöntem | WAPE | Sapma | RMSE (USD) |
|---|---:|---|---:|---:|---:|
| Ekim 1995 · 12 ay | 1.580 / 2.328 | Önceki kampanya modeli | %42,98 | −%4,62 | 13.753 |
| Ekim 1995 · 12 ay | 1.580 / 2.328 | Son haftalara ağırlık | %39,21 | −%11,55 | 13.770 |
| Ekim 1995 · 12 ay | 1.580 / 2.328 | Eşit karışım | %40,84 | −%8,08 | 13.682 |
| Kasım 1996 · 6 ay | 742 / 1.164 | Önceki kampanya modeli | %37,70 | −%7,34 | 17.293 |
| Kasım 1996 · 6 ay | 742 / 1.164 | Son haftalara ağırlık | %34,73 | −%18,64 | 18.093 |
| Kasım 1996 · 6 ay | 742 / 1.164 | Eşit karışım | %35,65 | −%12,99 | 17.601 |

1995 başlangıcı önceki çalışmada görüldü. Kasım 1996–Nisan 1997 altı aylık ayrı karşılaştırmadır. Eşit karışım her iki dönem incelendikten sonra eklenen keşif adayıdır. Artık bu dönemler bağımsız test olarak tekrar kullanılamaz. %30 hedefine hiçbir aday ulaşmadı. Sistem varsayılanı değiştirilmedi.

## Tekrar çalıştırma

Proje kökünde daha önce indirilen data/raw/dominicks/wcer-csv.zip ile çalıştırılır. Sonuçlar artifacts/evaluations/repeat-gbp/cereal-gap.csv dosyasına yazılır.

```powershell
$env:PYTHONPATH='backend;scripts'
backend/.venv/Scripts/python.exe scripts/cereal_gap.py
backend/.venv/Scripts/python.exe -m pytest -q scripts/test_cereal_gap.py scripts/test_cereal_pace.py scripts/test_repeat_gbp.py scripts/test_hurdle_gbp.py
```
