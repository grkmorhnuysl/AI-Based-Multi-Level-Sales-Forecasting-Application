# Merkezi deney kaydı · 13 Aralık 2026

Kök artifacts/evaluations/astra. C = d11003f6388fed78, M = 28aebe8f11a07edf, I = iowa/fd75c880df1b6004. Her dizinin manifest.json kaydı kaynak, kod, sürüm, tohum, parametreler ve zaman bölümlerini taşır. Dönemler tahminin ilk ayına göre adlandırılır. Aylık çıktılar NPZ, toplu ölçümler CSV. Veriler [kaynak denetimi](ASTRA_IOWA.md) ve [önceki deneyler](ASTRA_INVENTORY.md) ile birlikte okunmalı. WCER ZIP SHA-256 2d4a59f88e4b97257c566f7c62fcccfdf9d5971891a617316ab21ea61c8d24c2.

| ID | Protokol ve kayıt | Karar ve gerekçe | Sonraki adım |
|---|---|---|---|
| CER-DIST-01 | [Plan](ASTRA_RESEARCH_PLAN.md), C/summary.csv, diagnostics.csv, segments.csv | peer50 farkı −0,184 puan, bias ve RMSE yetersiz | Kampanya dağılımlarını ayır |
| CER-MIX-02 | [İkinci aşama](ASTRA_FOLLOWUP.md), M/board.csv, origins.csv | Dinamik olasılık middle MAE'sini %0,51 iyileştirdi, seyrek eşik aşıldı | Gerçekten önceden yayımlanan kampanya planı gerekli |
| IA-REV-01 | [İkinci aşama](ASTRA_FOLLOWUP.md), I/board.csv, costs.csv | store50 MAE kazancı %10,31, geliştirme kapısı geçti | Seçim kilidi |
| IA-TEST-01 | [Seçim](ASTRA_SELECTION.md), I/lock.json ve holdout.json | 2017 RMSE %15,41 arttı, ret | Geçmiş hata ile ürün bazlı ağırlık |
| IA-OOF-02 | [Protokol](ASTRA_OOF.md), I/oof.csv | 13 başlangıçta local MAE 1.942, store50 2.025, RMSE de düştü | Yeni yıllara kilitli uygulama |
| IA-FWD-03 | [Son protokol](ASTRA_FORWARD_PROTOCOL.md), I/forward/lock-YYYY.json ve summary.csv | MAE −%8,75, RMSE −%7,35, Iowa araştırma sınırları geçti | Yeni ürün, stok ve raporlama sürekliliği denetimi |

## Yürütme ve yeniden başlatma

- CER-DIST-01 ve CER-MIX-02 önceki WCER haftalarına genişleyen 29 başlangıçta sabit kohortla, IA-REV-01 2012'den başlayıp 25 başlangıçta aynı yöntemle çalıştı. Tam özellikler ve her adayın parametreleri sürümü özetlenmiş betiklerdedir. Ağaç tohumları 42. Aynı kaynak ve kodla biten başlangıçlar atlanır. İçerik değişirse ilk üç koşunun yeni klasör oluşturduğunu kontrol et. OOF hızlı toplu hesaplama. İleri koşu bir defada bir sonraki yılı kilitler. Kilitli girdiler değişirse durur. Yerel dosyalar Git dışında olduğundan başka makinede otomatik taşınmaz.
- İlk koşunun eğitim ve çıkarımı referanslarla yaklaşık 113 sn, ikinci koşu 49 sn. Iowa 25 koşu için cash50 19,53 + 0,29 sn, store50 34,74 + 0,33 sn, Tweedie 23,20 + 0,30 sn. Son üç store50 eğitimi 4,68 / 6,19 / 7,80 sn, çıkarım yaklaşık 0,016 sn. Ortak veri hazırlama maliyeti ayrı. Süreler donanıma bağımlı. GPU kullanılmadı. Tepe RAM güvenilir biçimde kaydedilmedi.
- İlk 2014 indirmesi kesildi. Eksik kopyalar eğitimde kullanılmadı. İleri deney ilk başlatmada dönüş sayısı hatasıyla tahmin üretmeden durdu, kod düzeltildi. 2020 puanlamasında tekrar kontrolü durdurdu. Çözüm ve bağımsız hesap [burada](ASTRA_REPLICATION.md). 2017 kilidi 4b9e935c1202f5eb2bab8306af8267600d4339c023e212d817716a828cce7c1f.
- [Sonuç tabloları](MODEL_LEADERBOARD.md), [istatistik](MODEL_STABILITY_REPORT.md), [devam komutları](NEXT_SESSION_HANDOFF.md).

## 14 Aralık 2026 · katalog genişletme

Iowa 2012–2020, yalnız geliştirme. [Sonuçlar ve farklar](ASTRA_CATALOG_RESULTS.md). Kök artifacts/evaluations/astra/iowa/catalog. Kaynak SHA-256, parametre ve model sürümleri manifest.json içinde. Her tamamlanmış Ocak başlangıcı atomik NPZ olarak saklanır. Kod özeti değişirse farklı koşu dizini kullanılır.

| Deney | Protokol ve konum | Karar |
|---|---|---|
| IA-CATALOG-04 | [Plan](ASTRA_CATALOG_PROTOCOL.md) · 916443175de916e2 | %27,15 WAPE, 2/3 geçiş. Geniş kapsamda yayın yok. Yeni ürünlerin tekrar siparişlerini dene. |
| IA-REPEAT-05 | [Plan](ASTRA_STORE_PROTOCOL.md) · repeat/dd8e91eaa7fd2dcb | Ek ürünlerde MAE kazancı yok. Tek çarpan sınırı nedeniyle aylık dağıtım planlarını araştır. |

Başlangıç başına süreler ilk deneyde 4,34 / 6,44 / 9,36 sn, ikinci deneyde 9,07 / 12,44 / 15,91 sn. Ortak veri hazırlığı hariç. İkinci deneyde model eğitimi ve çıkarım ayrı ayrı NPZ timing alanında. İlk raporda karşılaştırıcı sabit mevsimsel olduğundan ikinci deney farkları tanımsızdı. Rapor ilk model adını kullanacak şekilde düzeltildi ve aynı tahminlerden yeniden hesaplandı. İki koşunun MAE, RMSE, bias, WAPE ve göreli MAE değerleri cent üzerinden bağımsız toplama ile doğrulandı.

## 14 Aralık 2026 · satış olasılığı ve tutar

[Sonuçlar, karar ve sonraki adım](ASTRA_TIMING_RESULTS.md). Kök artifacts/evaluations/astra. T = iowa/catalog/timing. Model, parametreler, kaynak özetleri ve program sürümleri ilgili manifest.json içinde. Her tamamlanmış yıl veya kapsam için ayrı NPZ kontrol noktası var. IA-RISK-07, IA-REPEAT-05 ve IA-TIMING-06 kayıtlı tahminlerini kullanır.

| ID | Yerel konum | Karar |
|---|---|---|
| [IA-TIMING-06](ASTRA_TIMING_PROTOCOL.md) | T/47389417877c2a6f | Ek ürünlerde MAE −%4,29, RMSE +54,06 USD. Geçmiş tahminlerle risk dengeleme sınandı. |
| [IA-RISK-07](ASTRA_RISK_PROTOCOL.md) | T/c3b21ba778e05ed3 | Ek grupta MAE −%4,50, tüm bilinenlerde geçiş 2/3. Ret. |
| [GBP-MIX-08](ASTRA_GBP_PROTOCOL.md) | gbp/cbb6211b80d62e85 | Ürün WAPE −1,42 puan, RMSE arttı. Müşteri etkisi belirsiz. Ret. |

İlk deney 20,74 / 27,07 / 36,52 sn, ikincide 2014–16 kapanmış tahminlerin yeniden üretimi 2,36 / 6,46 / 13,78 sn. GBP ürün 8,45 ve müşteri 4,19 sn. Ortak veri hazırlama hariç. GPU kullanılmadı, tepe bellek ölçülmedi. timing_diagnostics.csv, timing_origins.csv, weights.json ve board.csv dosyaları ilgili koşuların altında.

## [GBP-BULK-09 ve DC-OPEN-10](ASTRA_BULK_RESULTS.md) · 14 Aralık 2026

bulk/9ef271ee6bbd5306. GBP iki bileşen üründe +4,40 puan WAPE. DC yıllık MAE −%0,226. Her ikisi reddedildi. DC-COVER-10D kapsam tanısı raporda.

[IA-FAMILY-11](ASTRA_FAMILY_RESULTS.md) · Iowa 2018–2020 geliştirme. iowa/catalog/family/29bc475854e15887. Karma kayıpta ek ürün WAPE %47,03, risk_mix %45,51. RMSE koruması sağlanmadı. Ret. 2013 iç başlangıçlarında sonradan belirlenen grup yerine o gün bilinen tüm kodlar alındı. 2021 kapalı.

## 14 Aralık 2026 · [Iowa günlük tempo ve ürün payı](ASTRA_RECURRENCE_RESULTS.md)

Kök artifacts/evaluations/astra/iowa/catalog. Her klasörde manifest.json.

| Deney | Konum | Sonuç ve sonraki çalışma |
|---|---|---|
| IA-PACE-12 | pace/52a760d187a6af01 | Günlük sinyal yetersiz. Şirket hareketini ayır. |
| IA-SHARE-13 | share/d647b5dd44811b4a | Medyanın RMSE’si yükseldi. Kare kaybı ayrıca kontrol et. |
| IA-CHECK-14 | share/aff5fae82964330c | Kare kayıpta %25,52 WAPE fakat 2019 RMSE arttı. Sıçrama tekrarını ölç. |
| IA-RECURRENCE-15 | share/8d92b39d6a0ed3d1 | %25,36 WAPE ve %5,19 MAE kazancı. Geçiş 2/3. audit.json üç model özeti. |
| IA-INTERVAL-16 | share/8d92b39d6a0ed3d1/05165080b059d0d1 | %80 hedefi yalnız 2018’de sağlandı. Geleceğe dönük dağıtım ve fiyat planı gerekli. |

## [IA-LOCK-17 · 14 Aralık 2026](ASTRA_2021_RESULTS.md)

2012–2020 eğitim, 2021 tek başlangıç. IA-RECURRENCE-15 repeat_tw, tohum 42. Ana referans risk_mix. Ön kayıt ve SHA-256 değerleri raporda.

## [Iowa 18–20 · 14 Aralık 2026](ASTRA_ANNUAL_RESULTS.md)

IA-ANNUAL-18 yıllık pay, IA-VOLUME-19 adet ve fiyat, IA-OFFSET-20 Ocak dışı karşılaştırma. Üçü de kabul koşullarını geçemedi. Kayıt yolları ve protokoller raporda.

## [Iowa 21–22 · 14 Aralık 2026](ASTRA_ADOPTION_RESULTS.md)

IA-ADOPTION-21 adoption/6e336c188c8517f4 ve IA-REACH-22 reach/e84f179f93ae0ae6. Yeni kodlarda MAE %5,58 ve %12,54 arttı. İkisi de elendi.

## [Iowa 23–25 · 14 Aralık 2026](ASTRA_PULSE_RESULTS.md)

IA-PULSE-23 pulse/2407976167d98bab, IA-DAYS-24 days/39d212502bb3e3f2, IA-GROUP-25 group/f10e6dabd721023f. Üçü de elendi.

## [Iowa 26–27 · 14 Aralık 2026](ASTRA_QUANTITY_RESULTS.md)

IA-QUANTITY-26 quantity/003389d22ad42764 ve IA-PHASE-27 phase/6311165d782328ce. RMSE ve ek başlangıç istikrarı geçmedi.

## 14 Aralık 2026 · 28–30 ve UK MMO

IA-VARIANCE-28, GBP-BOUND-29, GBP-ANALOG-30 ve UK-MMO-01/02/03 kod, protokol, çıktı konumu ve ret nedenleri aşağıdaki iki raporda.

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
