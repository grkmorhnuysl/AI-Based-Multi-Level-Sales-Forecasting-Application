# ASTRA araştırma protokolü · 13 Aralık 2026

Git tabanı 95d89ca ve yereldeki cereal_stability dahil kaydedilmemiş çalışmalar. [Envanter](ASTRA_INVENTORY.md), [literatür](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/ASTRA_LITERATURE.md), [denetim](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/DATA_LEAKAGE_AUDIT.md). Uygulamadan ayrı araştırma. İlk koşudan önce sabitlendi.

## CER-DIST-01 · USD

Dominick’s WCER, 1990–91 tam 24 ay ve en az altı pozitif ayı olan 194 UPC. Hafta bitişine göre kayıtlı USD. Eğitim Eylül 1989'dan her başlangıcın öncesine genişler. Geliştirme başlangıçları Ocak 1992–Eylül 1993 ve Ekim 1995–Mayıs 1996 dahil her ay. Ortak tarihsel doğrulama, bağımsız test yok. 12 doğrudan çıktı. Eksik haftalı hedef bilinmiyor. Öngörü anında kapalı haftaların erişilebilir olduğu varsayılıyor. Geçmişte 26 gözlemi olan ürünler eğitimde, yalnız tam kapanan aylık etiketler. Test seçimi veya ayar taraması yok.

Referans middle, ikincil kıyas promo ve mevsimsel (geçen yıl eksikse trim). WAPE paydası aynı örneklemde sabit olduğundan mutlak hata için koşullu medyanı hedefle. Ortalama yerine ampirik dağılımı kullanmak sıçramaların büyüklüğü ve olasılığını birlikte hesaba katar.

1. **local50**. Geçmiş normal satış, mağaza erişimi, indirim, satış boşluğu, sıçrama aralığı ve boyutundan benzer ağaç yapraklarındaki oran dağılımını öğren. Büyük gözlemlerin noktayı sürüklemesini sınırlamayı bekliyoruz.
2. **peer50**. Takvim, geçmiş aynı sezon ve eşzamanlı hareket eden diğer ürünlerin geçmiş kampanya ve satışları zamanlamayı iyileştiriyor mu? İlişki nedensel ikame kanıtı sayılmayacak.
3. **peer55**. Aynı dağılımın %55 kantili ile eksik tahmin maliyetine duyarlılık. %10–90 aralığı ve sıçrama Brier skoru ayrıca ölçülecek.
4. **direct**. Aynı geniş özelliklerle doğrudan %55 kantil artırmalı ağaç. Yaprak dağılımının yöntem etkisini ayır.

Tanı için tahminler kilitlendikten sonra gerçekleşen kampanya yoğunluğu ve sıçrama sınıfı kusursuz bilinse geçmiş sınıf medyanlarının sonucu ne olurdu? Yalnız bilgi değeri senaryosu. Hedefe erişim, üretim özelliği veya teorik alt sınır sayılamaz.

Her adayda eşit başlangıç ortalaması WAPE ≤ %30, havuz mutlak bias ≤ %10, en az 24/29 WAPE geçişi, middle karşısında havuz MAE en az %5 azalsın ve RMSE artmasın. D01 segment koruması ayrıca kontrol edilsin. İdeal %25 ve ±%5. Ürün yolları eşleştirilmiş bootstrap, örtüşmeyen örnekler ve iki dönem ayrı. Gelecek için istatistiksel kanıt ve kapalı dış doğrulama ayrıca gerekli. [D01](decisions/D01-evaluation-policy.md) ve taslak GBP v2 aynen kalır. Donanım 12 mantıksal CPU, yaklaşık 31 GiB RAM, RTX 5070 Ti, 131 GiB boş disk. Koşu başına iki model iş parçacığı, CPU, birkaç dakika ve 2 GiB altında çalışma hedefi, tohum 42.

Araştırma segmentleri (D03 kararı açık) son 52 takvim haftasında kayıtlı ciroya göre ilk %20 ve bilinen haftaların en az yarısında satışsız olanlar. Yaprak ormanları 48 paralel ağaç, derinlik 6, örnek ve düğüm özellik payı 0,75, en az 40 ağırlık. Doğrudan model derinlik 3, 60 tur, öğrenme 0,06. Aynı kohortla çalışılır.

## [GBP-BULK-09 ve DC-OPEN-10](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/ASTRA_BULK_RESULTS.md) · 14 Aralık 2026

Büyük fatura ve açık sipariş hipotezleri tamamlandı. Kapsam değişimini gerçek satışsızlıktan ayıracak tarihli ürün kataloğu ve ileri teslimat kayıtlarını araştır.

## [Iowa 12–16 · 14 Aralık 2026](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/ASTRA_RECURRENCE_RESULTS.md)

Günlük tempo, göreli pay, sıçrama tutarlılığı ve aralıklar sınandı. Yeni öncelik önceden duyurulmuş fiyat ve dağıtım bilgisi. Aynı dönem üzerinde katsayı arama.

## [IA-LOCK-17 · 14 Aralık 2026](ASTRA_2021_RESULTS.md)

2021 değerlendirmesi kapandı. 2022+ açılmadan önce yalnız 2012–2020 içinde yıllık ürün toplamı ve aylık dağılım hatalarını ayrı karşılaştır.

## [Iowa 18–20 · 14 Aralık 2026](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/ASTRA_ANNUAL_RESULTS.md)

Yıllık pay, adet ve fiyat ayrımı ile başlangıç ayına duyarlılık incelendi. Yeni dağıtım verisi olmadan fiyat ortalaması ayarlama.

## [Iowa 21–22 · 14 Aralık 2026](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/ASTRA_ADOPTION_RESULTS.md)

Yeni kodlara özel iki deney tamamlandı. Düzenli ürünlerde mağaza bazlı zamanlamanın katkısını önceki tekrar özelliklerinden ayrı sınamak öncelikli.

## [Iowa 23–25 · 14 Aralık 2026](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/ASTRA_PULSE_RESULTS.md)

Aylık katsayı sınırı ölçüldü. Tedarikçi duyurularının sipariş öncesinde erişilebilir olduğunu doğrulamadan yeni girdi yapma.

## [Iowa 26–27 · 14 Aralık 2026](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/ASTRA_QUANTITY_RESULTS.md)

IA-26/27 sonrasında yıllık toplam bias ve yüksek hacimde kare hata ayrı izlenmeli. Aynı dönemlerde elle ürün eşiği ayarlama.

## 14 Aralık 2026 · 28–30 ve UK MMO

Aynı üç GBP tahmininin karışımı %30 için yetersiz. Öncelik uzun SKU geçmişi, önceden bilinen sipariş ve kampanya kayıtları. MMO ayrı piyasa.

[Deneyler 28–30](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/ASTRA_VARIANCE_RESULTS.md) · [UK MMO veri ve sonuçları](ASTRA_MMO_RESULTS.md)

## [CER-PLAN-31 ve CER-CYCLE-32 · 14 Aralık 2026](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/ASTRA_PLAN_RESULTS.md)

Geçmiş senaryo %33,47, 52 haftalık takvim %32,32 WAPE. İki aday elendi. %27,93 yalnız gerçekleşmiş fiyat ve kampanya tanısıdır. Sonraki araştırma için tahmin öncesi tarihli plan verisi aranmalı. MMO 2025 ve Iowa 2022+ kapalı.

## [CER-RIVAL-33, CER-CHOICE-34 ve CER-TIMING-35 · 14 Aralık 2026](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/ASTRA_RIVAL_RESULTS.md)

Rakipli %32,129, rakipsiz %32,127 WAPE. İkisi de 0/29 geçiş. Aynı beş tahmini konveks birleştirmede en iyi olası ortalama %30,986. Gerçek sıçrama zamanı ile %23,955 yalnız tanı. Sıradaki araştırma için tahmin öncesi kayıtlı plan ve sipariş sinyallerine öncelik ver. GBP varsayılanı korundu.

## [CER-PHASE-36, CER-ALERT-37 ve CER-SIZE-38 · 14 Aralık 2026](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/ASTRA_PHASE36_RESULTS.md)

Ürün döngüleriyle %31,992 WAPE, −%11,20 birleşik bias, 0/29 geçiş. %1 yanlış alarm sınırındaki sıralama tanısında %8,35 duyarlılık. Tutar modeline ek fayda görülmedi. Dış doğrulama yok. Sıradaki hipotez geçmişte kapanmış tahminlerle parasal kayıp farkı öğrenimi. GBP varsayılanı korundu.

[CER-COST-39](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/ASTRA_PHASE36_RESULTS.md) kapanmış geçmişin bulunduğu 17 başlangıçta değişiklik yapmadı. Ek kazanç yok. 151 test geçti.

## [CER-STORE-40, CER-TRAFFIC-41 ve CER-FOOTPRINT-42 · 14 Aralık 2026](ASTRA_STORE40_RESULTS.md)

Kampanyalı mağaza ağırlığı %31,995, müşteri trafiği %32,050, mağaza kapsamı %31,996 WAPE. Referans own %31,992. Kapsam düzeltmesi yalnız Temmuz 1992 başlangıcında %30 altına indi. ccount geçmiş müşteri sayısı kullanımı kaydedildi. GBP varsayılanı değişmedi.
