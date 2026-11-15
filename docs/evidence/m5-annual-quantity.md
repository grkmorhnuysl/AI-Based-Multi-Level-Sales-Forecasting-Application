# M5 yıllık ürün adedi karşılaştırması

M5 Forecasting Accuracy veri kümesinde geçmiş ürün satış adetleri
takvimle eşleştirildi. 36 tam ay ve Aralık başlangıçlı üç ayrı dönem
kullanıldı. Ürün kohortu ilk yılın satış geçmişiyle sabitlendi.
Yöntem ikinci yılın MAE ve RMSE sonuçlarına göre seçildi.
Üçüncü yıl yalnız seçilen yöntem ve seasonal naive referansıyla
karşılaştırıldı. [M5 yarışma verisi](https://www.kaggle.com/c/m5-forecasting-accuracy/data)

| Dönem | Aralık–Kasım |
| --- | --- |
| Geliştirme eğitimi | 2012–2013 |
| Yöntem seçimi | 2013–2014 |
| 12 aylık test | 2014–2015 |

## CA_1 mağazası

3.049 ürün serisinden eğitim döneminde uygun olan 1.868 ürün
test edildi. Testte 22.416 ürün-ay gözlemi vardı. Doğrulama,
önceki yılın aynı ayındaki satışın %25'i ile son 12 ay
medyanının %75'ini birleştiren yöntemi seçti.

| Yöntem | WAPE | MAE (adet) | RMSE (adet) | Toplam sapma |
| --- | ---: | ---: | ---: | ---: |
| Seasonal naive | %51,25 | 24,74 | 63,47 | +%5,51 |
| %25 seasonal naive + %75 medyan | %45,39 | 21,91 | 56,61 | +%4,70 |

MAE %11,44 azaldı ve RMSE düştü. 1.454 üründe mutlak hata azaldı,
395 üründe arttı ve 19 üründe eşit kaldı.
[Ölçümler ve SHA-256 değerleri](m5-annual-quantity.json)

## On mağaza toplamı

30.490 ürün-mağaza serisi ürün bazında toplandı. 3.049 ürün
arasından eğitimde uygun olan 2.208'i ve 26.496 ürün-ay gözlemi
test edildi. Doğrulama yine aynı karma yöntemi seçti.

| Yöntem | WAPE | MAE (adet) | RMSE (adet) | Toplam sapma |
| --- | ---: | ---: | ---: | ---: |
| Seasonal naive | %35,22 | 144,82 | 388,98 | +%0,44 |
| %25 seasonal naive + %75 medyan | %32,47 | 133,51 | 353,49 | +%0,90 |

MAE %7,81 azaldı ve RMSE düştü. 1.561 ürün iyileşti, 639 üründe
hata arttı ve 8 üründe eşit kaldı. Projenin göreli kuralı hem tek
mağazada hem on mağaza toplamında karşılandı. İşletme için mutlak
kabul sınırı belirlenmedi. Ölçüm ürün adetlerine ait. Online Retail II
cirosu ve müşteri tahmini için ayrı test gerekir. Canlı model
seçimi etkilenmedi. [Tam kapsam ölçümleri](m5-annual-all-stores.json)

Takvim Zenodo arşivinden, 30.490 serilik satış tablosu Nixtla'nın
yarışma aynasından alındı. ZIP içindeki satış dosyasının CRC'si
doğrulandı. CA_1 testi de aynı tam tablodan tekrarlandı ve ilk
ölçümle eşleşti. Ham satış dosyaları depoya eklenmedi.
[M5 takvimi](https://zenodo.org/records/10203108) · [Sıkıştırılmış veri aynası](https://github.com/Nixtla/m5-forecasts)

```powershell
uv run --project backend --locked python -m app.m5_quantity_benchmark calendar.csv sales_train_evaluation.csv m5-annual-quantity.json --store CA_1
uv run --project backend --locked python -m app.m5_quantity_benchmark calendar.csv sales_train_evaluation.csv m5-annual-all-stores.json
```
