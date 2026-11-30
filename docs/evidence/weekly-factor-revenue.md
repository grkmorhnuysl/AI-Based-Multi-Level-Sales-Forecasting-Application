# Haftalık mevsim ve ortak hareketle ciro tahmini

**29 Kasım 2026 · Online Retail II · Geriye dönük araştırma**

Aynı 2.403 ürün, 395 müşteri, pozitif brüt GBP ve tam takvim ayları kullanıldı. Sabit tahmin Kasım 2010 sonundan ilk 6 ve 12 ayı, Mayıs 2011 sonundan Haziran–Kasım arasındaki 6 ayı ölçer. Ay başı tahmini her ay aynı tarihte bir ay ileriye üretilir. Aralık 2010–Mayıs 2011 seçim ve Haziran–Kasım 2011 tarihsel kontrol pencereleridir. Bu dönemler önceden görülmüş. [SDD deney sözleşmesi](../contracts/experiment-v1.json) · [Ay başı referansı ve yeniden üretimi](ay-basi-kayan-pencere.md)

## Model karşılaştırması

Yedi günlük bloklar tahmin başlangıcına hizalandı. Eksik ilk hafta ve başlangıca ulaşmamış satışlar eğitime girmedi. Haftalık ciro ölçeğe göre bölündü, karekökü alındı ve seriler arası ortak haftalık değişimin 4 veya 12 ana bileşeni çıkarıldı. Bileşenler yıllık Fourier terimleri ve sönümlü bir adımlık artıkla ileriye taşındı. Ayrı aday aynı mevsim yöntemini her seri üzerinde tek başına uyguladı. Ek kontrol, her seriye ait son 26 haftalık dayanıklı ciro düzeyini takvime yaydı. Hafta tahminleri ayla kesişen gün sayısına göre bölündü ve skorlar yine GBP seri-ay gözlemlerinde hesaplandı. Önceki ortak ürün hareketi deneyi ilk yedi günün gerçekleşmelerini kullanıyordu. Bu çalışmada hedef aydaki ilk satış gerçekleşmeden bir tahmin üretildi. [Ana bileşenle tahmin](https://doi.org/10.1198/016214502388618960) · [Harmonik regresyon](https://otexts.com/fpptr/dhr.html) · [Önceki ay içi araştırma](aylik-ciro-guncellemesi.md)

Doğrudan tahminde adayın kendi ciro düzeyi kullanılır. İki aday, referansın aylık toplamını sabit tutarak seri dağılımını değiştirir. Sonraki küçük deneyde, modelin tahmininin %75’i ile önceki etkinlik düzeltmeli medyanın %25’i doğrudan birleştirildi. Bu karışım toplamı eşitleme zorunluluğu taşımaz. Ay başı seçiminde WAPE ile RMSE’nin aynı anda referansı geçmesi gerekir.

## Sabit altı aylık tahmin

| Başlangıç | Kapsam | Aday | WAPE % | MAE GBP | RMSE GBP | Bias % |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Kasım 2010 | Ürün | Önceki pooled medyan | 68,28 | 122,78 | 511,34 | +3,65 |
| Kasım 2010 | Ürün | Haftalık düzey | 73,57 | 132,30 | 546,62 | +9,85 |
| Kasım 2010 | Ürün | Tekil haftalık mevsim, doğrudan | **66,38** | 119,36 | 475,11 | +5,34 |
| Kasım 2010 | Ürün | Dört faktör ve %25 referans | 67,97 | 122,22 | 497,43 | +8,87 |
| Mayıs 2011 | Ürün | Önceki en düşük WAPE, fatura karışımı | 58,69 | 107,98 | 508,44 | −9,99 |
| Mayıs 2011 | Ürün | Haftalık düzey | 57,52 | 105,82 | 545,03 | −31,68 |
| Mayıs 2011 | Ürün | Tekil haftalık mevsim, doğrudan | 54,07 | 99,46 | 494,00 | −22,67 |
| Mayıs 2011 | Ürün | Dört faktör, doğrudan | 53,60 | 98,61 | 493,45 | −25,98 |
| Mayıs 2011 | Ürün | Dört faktör ve %25 referans | **53,24** | 97,95 | 476,19 | −19,70 |
| Kasım 2010 | Müşteri | Önceki %25 pooled medyan karışımı | 77,68 | 480,30 | 1.506,25 | +1,54 |
| Kasım 2010 | Müşteri | 12 faktör ve %25 referans | 74,08 | 458,01 | 1.488,60 | −23,46 |
| Mayıs 2011 | Müşteri | Önceki aktif medyan | 66,69 | 507,72 | 1.907,88 | −20,12 |
| Mayıs 2011 | Müşteri | 12 faktör ve %25 referans | 72,44 | 551,49 | 2.292,70 | −50,95 |

Ürün seviyesinde, aynı tekil haftalık mevsim adayı iki başlangıçta da önceki güçlü karşılaştırmayı WAPE ve RMSE’de geçti. Dört faktör ve %25 referans karışımı Mayıs başlangıcında önceki en düşük WAPE’ye göre 5,45 yüzde puan, MAE’de yaklaşık %9,3, RMSE’de yaklaşık %6,3 iyileşti. Toplam ciro tahmini yaklaşık %20 eksik kaldı. Yalnız haftalık düzey bu RMSE kazanımını sağlamadı. Müşteride ilk dönemde görülen iyileşme ikinci başlangıca taşınmadı. [Önceki altı aylık sonuçlar](invoice-revenue-research.md)

## On iki ay ve ay başı

| Kapsam | Sabit 12 ay yöntemi | WAPE % | MAE GBP | RMSE GBP | Bias % |
| --- | --- | ---: | ---: | ---: | ---: |
| Ürün | Önceki pooled medyan | 70,07 | 127,46 | 538,19 | +1,66 |
| Ürün | Dört faktör ve %25 referans | 70,80 | 128,78 | 507,11 | +14,78 |
| Müşteri | Önceki %25 pooled medyan karışımı | 74,26 | 512,27 | 1.712,61 | −7,79 |
| Müşteri | 12 faktör ve %25 referans | 72,51 | 500,19 | 1.780,35 | −26,05 |

Müşteride yıllık WAPE kazancına RMSE artışı ve daha büyük toplam eksik tahmin eşlik etti. Ürün ay başında %43,08 kontrol WAPE’si veren referans seçildi. Müşteri ay başında 12 faktörlü karışım seçimde %69,89 WAPE ve −%31,71 bias verdi. Aynı yöntem kontrolde %70,54 WAPE ve −%49,04 bias verdi. Kontrol referansı %66,18 WAPE ve −%22,40 bias. Adaylar canlı modele alınmadı. %25 hedefi açık.

## Doğrulama ve yeniden üretim

Günlük cirolar canonical aylık seriler ve ürün referansındaki gerçekleşme satırlarıyla kontrol edildi. Hedef ay satışları değiştirildiğinde bileşenler ve tahminler aynı kaldı. Tam haftaların sınırı, aylar arasında haftalık tutar bölüşümü, referans toplamı ve %25 karışım örneklerle sınandı. Deney çevrimdışı çalışır. Dört kapsam, API, worker, DB ve kullanıcı arayüzü sözleşmeleri korunur. [Deney kodu](../../backend/app/weekly_factor_revenue.py) · [Kesim testleri](../../backend/tests/test_weekly_factor_revenue.py) · [RAD/SDD izlenebilirliği](rad-sdd-izlenebilirlik.md)

PostgreSQL 16.16 üzerinde 156 backend testi, canlı API ve worker ile 9 Chrome uçtan uca testi ve 6 veri sözleşmesi testi geçti. Backend, mevcut Starlette kullanımdan kaldırma uyarısını verdi. Yerel backend test kaydı `artifacts/evaluations/goal-academic/weekly-factor-pytest.xml` dosyasında.

```powershell
$dir = 'artifacts/evaluations'
uv run --project backend --locked --extra forecasting python -m app.weekly_factor_revenue data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json "$dir/selection-repeat-reference.csv" "$dir/control-repeat-reference.csv" "$dir/weekly-factor-comparison.json"
```

Yerel sonuç `artifacts/evaluations/goal-academic/weekly-factor-comparison.json`. SHA-256 `357b99240b96069ea4d487eb4b312e07d746825197036563ecef7b110670a5ea`. Bütün adaylar ve WAPE, MAE, RMSE, bias, sıfır sayısı ve gözlem sayıları bu çıktıda yer alır. Karışım ve düzey kontrolü eklenmeden önceki çalıştırmada mevcut olan 1.210 sonuç alanı son çıktıyla birebir eşleşti.
