# Ürün ve müşteri cirosunda medyan terfi kontrolü

Online Retail II kapsamlarında seasonal naive, son 12 tam ayın
medyanı ve bu ikisini karıştıran iki sabit ağırlık karşılaştırıldı.
Kasım 2010'da dondurulan 2.403 ürün ve 395 müşteri serisi kullanıldı.
Yöntem Aralık 2010–Mayıs 2011 doğrulama penceresinde seçildi.
Seçim için seasonal naive'a göre en az %5 MAE azalması ve
RMSE'nin kötüleşmemesi şartı uygulandı.

Medyan iki kapsamda da seçildi. Mayıs 2011 sonuna kadar olan
veriyle yeniden eğitilen aynı yöntem, Haziran–Kasım 2011 döneminde
referansla karşılaştırıldı. Bu dönem F09'da da kullanılmış tarihsel
holdout'tur. Aday seçimi bu dönemin gerçekleşmelerine bakmadan
yapıldı. F09'un kayıtlı deney dosyaları ve seçimleri korundu.

| Kapsam | Yöntem | Test WAPE | Test MAE (GBP) | Test RMSE (GBP) | Toplam ciro sapması |
| --- | --- | ---: | ---: | ---: | ---: |
| Ürün | Seasonal naive | %91,99 | 169,24 | 726,62 | +%44,08 |
| Ürün | 12 aylık medyan | %61,56 | 113,25 | 547,89 | −%9,33 |
| Müşteri | Seasonal naive | %88,78 | 675,93 | 2.376,41 | +%14,10 |
| Müşteri | 12 aylık medyan | %69,06 | 525,79 | 1.942,86 | −%23,33 |

Medyan ürün MAE'sini %33,08, müşteri MAE'sini %22,21 düşürdü.
İki kapsamda RMSE de düştü. Müşteri toplamındaki düşük tahmin
eğilimi büyüdü. WAPE düzeyi ve sapma, tekil stok veya müşteri
kararları için varsayılan yöntemi değiştirmeye yeterli kanıt
sağlamıyor. Tablodaki sonuçlar altı aylık tahminlere ait.

Arayüzdeki deneysel seçim ve API'deki `method: "median_12"`
yalnız eşleşen canonical Online Retail II verisinde uygun ürün ve
müşteri serileri için açıktır. Yayınlanan modelin provenance alanı
yöntemi ve artifact checksum'unu içerir. Mevcut kayıtlar ve
otomatik baseline davranışı sürer.

Varsayılan yöntem için sıradaki kabul koşusu, daha yeni bir
bağımsız veri kümesinde aynı kohort üzerinde ayrı eğitim,
doğrulama ve 12 aylık test pencereleri gerektirir. Göreli MAE
ve RMSE koşullarına ek olarak toplam sapma ve işletmenin
karar toleransı gözden geçirilir.

| Ölçüm | Dönem |
| --- | --- |
| Geliştirme fit | Aralık 2009–Kasım 2010 |
| Yöntem seçimi | Aralık 2010–Mayıs 2011 |
| Son karşılaştırma | Haziran–Kasım 2011 |

[Sayısal çıktı, metrikler ve canonical SHA-256](forecast-promotion.json)

```powershell
uv run --project backend --locked python -m app.forecast_promotion data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json docs/evidence/forecast-promotion.json
```

## Yeni veriyle yıllık doğrulama

Yıllık değerlendirme Aralık'ta başlayan ardışık 36 tam ay ister.
İlk 12 ay eğitim ve kohort seçimi, sonraki 12 ay yöntem seçimi,
son 12 ay test içindir. Test modeli ilk 24 ayla yeniden eğitilir.
Bir kısmi veya eksik ay koşuyu durdurur. Yalnız bir kapsam
hazırsa `--scope product` veya `--scope customer` kullanılabilir.

Hata ve toplam sapma sınırlarını test sonuçlarına bakmadan
belirleyin. JSON çıktısındaki `annual_acceptance` işletme
eşiklerinin sonucunu, `test_passed_relative_gate` referansa göre
iyileşmeyi ayrı gösterir. `annual_promotion_passed` için ikisi de
gerekir. Eşikler verilmezse metrikler raporlanır ve işletme
kabulü ölçülmemiş olarak kalır. Bu komut canlı modeli güncellemez.

```powershell
uv run --project backend --locked python -m app.forecast_promotion fresh.csv fresh.profile.json docs/contracts/experiment-v1.json annual-results.json --annual-start 2022-12 --scope product
```

`--max-wape` ve `--max-absolute-bias` seçenekleri yüzde puanı
cinsinden eşik alır. Örnekteki Aralık başlangıcını verinin ilk
tam mali yılına göre değiştirin. Mevcut Online Retail II kaydında
yalnız 24 tam ay olduğu için yıllık kabul hesaplanamaz.
