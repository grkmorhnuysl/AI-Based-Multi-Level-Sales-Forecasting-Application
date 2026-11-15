# Aylık ürün ve müşteri tahminlerinin dönem kontrolü

Kasım 2010'da dondurulan 2.403 ürün ve 395 müşteri serisinde bir ay
ileriye tahminler üretildi. Yöntem seçimi Aralık 2010–Şubat 2011
sonuçlarıyla yapıldı. Mart–Mayıs 2011 kontrolünde her tahmin yalnız
ilgili tarihte bilinen gerçekleşmeleri kullandı. Bu aylar önceki
validation karşılaştırmasında da yer aldığı için kontrol keşifseldir.

| Kapsam | Seasonal naive WAPE | İlk üç ayda seçilen yöntem | Kontrol WAPE | Segment seçimi WAPE |
| --- | ---: | --- | ---: | ---: |
| Ürün | %102,25 | Son 3 ay ortalamasının yarısı | %64,76 | %64,69 |
| Müşteri | %104,53 | Son 12 ay medyanı | %71,32 | %72,67 |

Ciro ve satış sıklığı segmentleri Kasım 2010 öncesindeki bilgiyle
oluşturuldu. Yüksek cirolu düzenli serilerde segment seçimi ürünlerde
%61,93, müşterilerde %60,64 WAPE verdi. Düşük cirolu seyrek ürünlerde
%105,74, yüksek cirolu seyrek müşterilerde %108,57 WAPE görüldü.

Toplam ciroyu geçmiş paylarla dağıtan iki aday da denendi. Ek
kalibrasyon deneyinde ilk üç ayla öğrenilen TSB çarpanı ürünlerde
%64,18 WAPE verdi. Bu ek deney için aynı kontrol ayları kullanıldı.
Müşteride seçilen 12 ay medyanı, kalibre edilen üç adaydan daha
düşük hata verdi.

Kohort toplamı ayrı bir ölçümdür. Tahminler ay başına toplandığında
ilk üç ayda seçilen yöntemlerin WAPE değeri ürün kohortunda %47,70,
müşteri kohortunda %27,32 oldu. Tekil seri hataları ayrı raporlandı.

Haziran–Kasım 2011 kilitli testi yeniden açılmadı. Bu keşif çalışması
canlı model seçimini değiştirmedi. Yeni doğrulama dönemi için daha yeni
tam ay verisi gerekiyor.

```powershell
uv run --project backend --locked python -m app.rolling_revenue data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json artifacts/evaluations/rolling-revenue.json
```
