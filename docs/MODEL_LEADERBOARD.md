# Yıllık ürün cirosu · 13 Aralık 2026

Her satır tek başlangıçtan 12 ayrı aylık tahminler içerir. WAPE, başlangıç yüzdelerinin eşit ortalaması. Bias, MAE ve RMSE tüm ölçülebilir tahminler üzerinden havuzlanmıştır. Bias = 100 × ∑(tahmin − gerçek) / ∑gerçek. MAE ve RMSE birimi ürün-ay başına USD. Geçiş sayısı yalnız WAPE ≤ %30. Farklı işletmeler kendi referanslarıyla değerlendirilir.

## Dominick’s Cereals · 29 görülmüş başlangıç

| Model | WAPE % | Bias % | MAE | RMSE | Geçiş |
|---|---:|---:|---:|---:|---:|
| Önceki middle | 32,421 | −11,05 | 4.950 | 12.921 | 0 |
| promo | 34,302 | −3,73 | 5.238 | 12.591 | 0 |
| Önceki yıl, eksikte trim | 44,266 | +2,84 | 6.808 | 15.586 | 0 |
| local50 | 32,261 | −13,80 | 4.922 | 13.035 | 3 |
| peer50 | 32,237 | −13,80 | 4.914 | 12.997 | 2 |
| peer55 | 32,311 | −11,44 | 4.932 | 12.897 | 0 |
| direct | 32,321 | −11,41 | 4.935 | 12.918 | 0 |
| Sabit olasılıklı karışım | 32,418 | −12,89 | 4.942 | 13.000 | 0 |
| Öğrenilen kampanya karışımı | 32,285 | −11,71 | 4.925 | 12.881 | 1 |

Hiçbiri kabul edilmedi. Daha önceki skew_half ortalaması %32,223, ortalama bias −%13,236. Yeni adaylar bu WAPE'yi de geçemedi. [Eski sonuçların doğrulaması](ASTRA_INVENTORY.md).

## Iowa · 25 geliştirme başlangıcı

| Model | WAPE % | Bias % | MAE | RMSE | MAE kazancı % |
|---|---:|---:|---:|---:|---:|
| Mevsimsel | 24,043 | −1,07 | 2.388 | 10.203 | — |
| Medyan | 24,567 | −7,43 | 2.442 | 13.335 | −2,26 |
| Yakın dönem ve takvim | 24,246 | −0,89 | 2.410 | 12.007 | −0,90 |
| cash50 | 21,584 | −6,65 | 2.145 | 9.406 | 10,18 |
| store50 | 21,553 | −6,48 | 2.142 | 9.408 | 10,31 |
| Tweedie | 22,404 | −2,30 | 2.226 | 9.395 | 6,78 |
| Eşit karışım | 21,691 | −4,39 | 2.156 | 9.106 | 9,74 |

Tümü 25/25 WAPE ve bias eşiklerini sağlıyor. Tweedie ve eşit karışım seyrek ürün MAE'sini sırasıyla %124,08 ve %40,69 artırdığı için elendi. [Seçim kuralı](ASTRA_SELECTION.md) store50'yi seçti.

## Iowa · kilit sonrası ilk test

| 2017 | WAPE % | Bias % | MAE | RMSE | MASE | RMSSE |
|---|---:|---:|---:|---:|---:|---:|
| Mevsimsel | 19,980 | −1,68 | 2.079 | 9.728 | 0,680 | 0,657 |
| store50 | 19,621 | −3,84 | 2.042 | 11.227 | 0,593 | 0,560 |

**Ret.** MAE %1,795 azaldı, RMSE %15,409 arttı. [İstikrar raporu](MODEL_STABILITY_REPORT.md).

## Iowa · izleyen geliştirme, Ocak 2015–Ocak 2016

13 başlangıçta mevsimsel %21,453 WAPE ve 8.657 RMSE, store50 %20,172 ve 9.085, global ağırlık %19,674 ve 8.649, ürüne göre daraltılmış ağırlık %19,344 ve 8.283. Bunlar 2017 başarısızlığı sonrasında aynı geliştirme verilerinde yapılan karşılaştırmalardır. 2017 yeniden puanlanmadı.

## Iowa · IA-FWD-03, yeni üç yıllık değerlendirme

| Başlangıç | Referans WAPE % | Yeni WAPE % | Yeni bias % | Referans RMSE | Yeni RMSE |
|---|---:|---:|---:|---:|---:|
| Ocak 2018 | 20,68 | 19,27 | −3,90 | 11.417 | 11.277 |
| Ocak 2019 | 22,45 | 19,89 | −0,96 | 13.643 | 11.927 |
| Ocak 2020 | 31,22 | 28,67 | −7,16 | 19.412 | 18.048 |

**Iowa araştırma kapısı geçti.** Ortalama %24,78 → %22,61 WAPE, 3/3 geçiş. Havuz WAPE %24,92 → %22,74. Bias −%3,03 → −%4,07. MAE 2.726,43 → 2.487,91 USD (−%8,75), RMSE 15.201,87 → 14.084,93 USD (−%7,35). Referansın mutlak toplam sapması daha düşük. [Bağımsız hesap ve sınırlar](ASTRA_REPLICATION.md).

## 14 Aralık · IA-CATALOG-04 ve IA-REPEAT-05

[Geniş katalog sıralaması](ASTRA_CATALOG_RESULTS.md). Tüm bilinenlerde mevsimsel %31,10, çekirdek ve mevsimsel yedek %29,34, çekirdek ve doğrudan aktarım %27,81, çekirdek ve yaşam döngüsü %27,15. Sonuncusu %12,66 MAE kazancına rağmen 2/3 geçiş nedeniyle reddedildi. Görülmüş 2018–2020 geliştirmesi.

## 14 Aralık · dağılım ve risk modelleri

[Ayrıntılı sıralama](ASTRA_TIMING_RESULTS.md). Bilinen tüm Iowa ürünlerinde life %27,15, iki aşamalı medyan %26,77, olasılığa göre kısıtlı karışım %26,75. Ek ürünlerde en iyi ortalama %45,51. GBP 12 aylık ürün ortak kantil %64,78, müşteri eşit karışım %75,97. Adayların hiçbiri kabul edilmedi.

## [GBP-BULK-09 ve DC-OPEN-10](ASTRA_BULK_RESULTS.md) · 14 Aralık 2026

Geliştirme. Ürün ortak kantil %64,783, iki Tweedie %69,182. Müşteri takvim %76,080, iki Tweedie %77,221. Ayrı DataCo sevk hedefinde ortalama %16,005 → %15,976. Üretim sırası değişmedi.

[IA-FAMILY-11](ASTRA_FAMILY_RESULTS.md) · Iowa 2018–2020 geliştirme. iowa/catalog/family/29bc475854e15887. Karma kayıpta ek ürün WAPE %47,03, risk_mix %45,51. RMSE koruması sağlanmadı. Ret. 2013 iç başlangıçlarında sonradan belirlenen grup yerine o gün bilinen tüm kodlar alındı. 2021 kapalı.

## [Iowa 12–16 · 14 Aralık 2026](ASTRA_RECURRENCE_RESULTS.md)

Bilinenlerde risk_mix %26,751 → repeat_tw %25,362 WAPE, −%6,650 bias, MAE 907,03 ve RMSE 7758,10 USD. Sabit grupta %21,144. Kare kayıplı yan aday %25,349 fakat 2019 RMSE yükseldi.

## [IA-LOCK-17 · 14 Aralık 2026](ASTRA_2021_RESULTS.md)

2021 Iowa bilinen 9.905 ürün WAPE risk_mix %33,40, repeat_tw %33,80, mevsimsel %39,34. Aday reddedildi.

## [Iowa 18–20 · 14 Aralık 2026](ASTRA_ANNUAL_RESULTS.md)

2018–2020 Ocak, bilinen ürünlerde ortalama WAPE risk_mix %26,75, repeat_tw %25,36, annual %25,27, price3 %25,22. Ocak dışı kontrol başarısız.

## [Iowa 21–22 · 14 Aralık 2026](ASTRA_ADOPTION_RESULTS.md)

2018–2020 Iowa tüm bilinenler ortalama WAPE risk_mix %26,75, tekrar %26,88, mağaza çarpımı %27,04.

## [Iowa 23–25 · 14 Aralık 2026](ASTRA_PULSE_RESULTS.md)

Iowa 2018–2020 ortalama WAPE repeat_tw %25,362, büyük alım %25,385, tatil %25,347, grup %25,342. Ek katkı aralıkları sıfırı kapsıyor.

## [Iowa 26–27 · 14 Aralık 2026](ASTRA_QUANTITY_RESULTS.md)

Ocak 2018–2020 ortalama WAPE price3 %25,2171, quantity %25,1887, phase %25,1848. phase RMSE 7710,48 USD, price3 7687,50 USD.

## 14 Aralık 2026 · 28–30 ve UK MMO

MMO karma geliştirmede %26,62, 2024 doğrulamada %20,21. MAE ve RMSE engeli. Iowa oynaklık %25,19 ve Online Retail II komşuluk %68,55. Ayrı piyasalar arası sıralama yapılmaz.

[Deneyler 28–30](ASTRA_VARIANCE_RESULTS.md) · [UK MMO veri ve sonuçları](ASTRA_MMO_RESULTS.md)

## [CER-PLAN-31 ve CER-CYCLE-32 · 14 Aralık 2026](ASTRA_PLAN_RESULTS.md)

Geçmiş senaryo %33,47, 52 haftalık takvim %32,32 WAPE. İki aday elendi. %27,93 yalnız gerçekleşmiş fiyat ve kampanya tanısıdır. Sonraki araştırma için tahmin öncesi tarihli plan verisi aranmalı. MMO 2025 ve Iowa 2022+ kapalı.

## [CER-RIVAL-33, CER-CHOICE-34 ve CER-TIMING-35 · 14 Aralık 2026](ASTRA_RIVAL_RESULTS.md)

Rakipli %32,129, rakipsiz %32,127 WAPE. İkisi de 0/29 geçiş. Aynı beş tahmini konveks birleştirmede en iyi olası ortalama %30,986. Gerçek sıçrama zamanı ile %23,955 yalnız tanı. Sıradaki araştırma için tahmin öncesi kayıtlı plan ve sipariş sinyallerine öncelik ver. GBP varsayılanı korundu.

## [CER-PHASE-36, CER-ALERT-37 ve CER-SIZE-38 · 14 Aralık 2026](ASTRA_PHASE36_RESULTS.md)

Ürün döngüleriyle %31,992 WAPE, −%11,20 birleşik bias, 0/29 geçiş. %1 yanlış alarm sınırındaki sıralama tanısında %8,35 duyarlılık. Tutar modeline ek fayda görülmedi. Dış doğrulama yok. Sıradaki hipotez geçmişte kapanmış tahminlerle parasal kayıp farkı öğrenimi. GBP varsayılanı korundu.

[CER-COST-39](ASTRA_PHASE36_RESULTS.md) kapanmış geçmişin bulunduğu 17 başlangıçta değişiklik yapmadı. Ek kazanç yok. 151 test geçti.

## [CER-STORE-40, CER-TRAFFIC-41 ve CER-FOOTPRINT-42 · 14 Aralık 2026](ASTRA_STORE40_RESULTS.md)

Kampanyalı mağaza ağırlığı %31,995, müşteri trafiği %32,050, mağaza kapsamı %31,996 WAPE. Referans own %31,992. Kapsam düzeltmesi yalnız Temmuz 1992 başlangıcında %30 altına indi. ccount geçmiş müşteri sayısı kullanımı kaydedildi. GBP varsayılanı değişmedi.
