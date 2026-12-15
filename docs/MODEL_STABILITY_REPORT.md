# Kararlılık ve hata kaynakları

13 Aralık 2026 · [Sıralama](MODEL_LEADERBOARD.md) · [Kayıt](EXPERIMENT_REGISTRY.md)

## Dominick’s

- Erken ve geç grupta middle %31,75 → %34,18, peer50 %31,39 → %34,45. Ortak hareket ve takvim paketinin local50'ye göre ortalama katkısı yalnız 0,024 puan. Bu iki bileşenin ayrı etkisi bu tasarımdan çıkarılamaz. En kötü başlangıç Ekim 1995. peer50 standart sapması 1,73 puan, en kötü WAPE %36,27. Tüm 12 ayında en az bir gözlem olan 12 başlangıçta %31,73. En büyük 10 hariç %30,47. Hiçbiri ana puanlama maskesini değiştirmiyor.
- peer50 WAPE farkı −0,184 puan, ürün yollarını 2.000 kez eşleştirilmiş yeniden örnekleme aralığı [−0,391, −0,006]. MAE kazancı %0,73. RMSE 75,47 USD arttı. Yüksek hacimde MAE yaklaşık aynı, seyreklerde 666'dan 742'ye çıktı. Olağan aylarda %20,54 → %19,85, sıçramalarda %58,87 → %59,70. Ufuk grupları 1–3, 4–6, 7–12 için %29,00 / %31,89 / %34,08. Erken dönemdeki kazanım genellenmiyor.
- Yaprakların ağırlıklı ampirik dağılımında %10–90 aralığı ortalama %78,97 kapsama ve 11.367 USD genişlik verdi. Brier 0,10666, sabit 0,11122. Sıçrama tanımı geçmiş medyanı pozitif olanlarla sınırlı. Yapraklar aynı eğitim verisinde öğrenildi, dağılımın kalibrasyonu garanti değil.
- SALE yoğunluğu sınıflandırıcısı sabit olasılığı Brier ile 29/29 geçti (0,12561 ve 0,13749). Karışımda öğrenilen olasılığın sabit olasılığa katkısı yalnız 0,133 puan. middle farkı için aralık [−0,321, +0,042]. Ufuklarda %29,10 / %32,02 / %34,07. Seyrek grup MAE'si %11,87 arttı. Sınıf tahmini iyileşse de kampanyanın kesin ayı ve büyüklüğü güvenilir biçimde öğrenilemedi.
- **Yalnız bilgi değeri tanısı.** Sınıfı gerçekleşmeden okuyup geçmiş sınıf medyanını seçmek %29,60, iki ayrı dağılımı seçmek %28,86 verdi. İkinci durumda bile yalnız 22/29 WAPE geçişi var. Sıçrama sınıfı sonradan bilindiğinde basit medyanlar %24,41 verdi. Bu oranların tanımı gerçekleşen ciroyu içerir. Planlı kampanya takvimi aynı şey değildir. Bu senaryolar uygulanabilir model, nedensel kazanç veya tahmin edilebilirlik alt sınırı sayılamaz.

## Iowa

- Geliştirme 649.800 tahmin, 77.976 farklı ürün-ay. store50 ortalama %21,553, standart sapma 1,574 puan, en kötü Ocak 2014 %24,332. Birbirinden ayrık Ocak başlangıçları %24,33 / %20,90 / %19,75. Ufuklar %20,43 / %21,53 / %22,10. En büyük 10 hariç %22,14. Segment MAE değişimi yüksek hacimde −%8,05, seyreklerde −%40,83.
- Mevsimsele karşı WAPE farkının ürün bootstrap aralığı [−3,345, −1,572] puan. Ancak cash50'ye karşı 17/25 kazanım ve [−0,107, +0,062]. Mağaza ve adet özelliklerinin bağımsız faydası belirsiz.
- Kilitli 2017'de 25.992 tahmin, 11.620 kayıtsız ürün-ay, 1.379 işlemli kohort ürünü ve bilinen yıllık cironun %85,99'u. Aylık ufuk gruplarında %19,15 / %18,84 / %20,20. Yüksek hacimde MAE 8.412 → 8.546, seyrekte 73,12 → 58,04. Seyrek grupta WAPE %118,33 ve bias −%52,37. Genel oran bu riski gizliyor. Ürün bootstrap farkı [−1,377, +0,703] puan. 1.100 üründe azalan, 1.066 üründe artan mutlak hata var.
- 2016 cirosuyla belirlenen ilk 10 ürün kare hata toplamındaki net artışın %93,37'sini, sonradan en büyük farkı gösteren tek ürün %76,08'ini açıklıyor. İlk 10 hariç WAPE %21,24 → %20,06 fakat RMSE yine 8.354 → 8.478. Özellikle Şubat, Mayıs ve Ekim'deki büyük hatalar belirleyici. Ürünler çıkarılmadı.
- IA-OOF-02 aşamasında geçmişten tahmin edilen store50 %80 aralığı yaklaşık %85,3 kapsama ve 7.077 USD genişlik verdi. Aynı hedef ayı farklı ufuklarda yeniden kullanan artıklar bağımlı. Nokta ağırlıkları ise her hedef ay için en eski kapalı tahmini bir defa kullanıyor. Ocak 2015 ve Ocak 2016 olarak iki ayrık pencere var. Ön protokoldeki tek pencere ifadesi sayım hatasıydı.

## Yorum sınırları

MASE ve RMSSE eğitimde 12 ay farklarının mutlak ve karesel ortalamasıyla ürün bazında ölçeklenip seri ortalaması alınarak hesaplandı. Ölçeği sıfır veya tanımsız ürünler yalnız bu iki istatistikte dışarıda, sayılar CSV kayıtlarında. Medyan hata işaretli. Zaman bağımlılığı nedeniyle ürünün tüm başlangıçları ve ufukları birlikte örnekleniyor. Bu aralıklar ürün bileşimine duyarlılığı gösterir. Ortak şoklar, çoklu aday seçimi ve seri bağımlılığını tümüyle çözmez. Üç ayrık yıl ile güvenilir asimptotik Diebold–Mariano veya zaman bloğu çıkarımı yapılmadı.

## IA-FWD-03 · üç ayrık ileri pencere

Ortalama WAPE %22,61, başlangıçlar arası standart sapma 4,29 puan, en kötü 2020 %28,67. Mevsimsele göre farkın eşleştirilmiş ürün aralığı [−2,495, −1,895] puan. Geçmişe göre yüksek hacim ve seyrek segmentlerde MAE sırasıyla %8,10 ve %28,93 azaldı. MAE ve RMSE her yıl iyileşti. [Bağımsız hesap](ASTRA_REPLICATION.md).

| Yıl | 1–3 WAPE % | 4–6 WAPE % | 7–12 WAPE % | MASE | RMSSE |
|---|---:|---:|---:|---:|---:|
| 2018 | 17,03 | 18,24 | 20,69 | 0,563 | 0,528 |
| 2019 | 18,41 | 20,04 | 20,44 | 0,556 | 0,524 |
| 2020 | 20,92 | 37,25 | 27,69 | 0,800 | 0,726 |

Üç yılın tamamı yıllık hedefi geçti. 2020 ikinci çeyreği belirgin biçimde daha zor. Yeni ağırlıklar doğrulama yılları boyunca sabit kaldı. Genişleyen ağaç eğitimi nedeniyle yıllar birbirinden istatistiksel olarak bağımsız kabul edilmedi. Son karışımın güven aralığı ile store50 için daha önce ölçülen tahmin aralığı birbirine aktarılmamalı.

## 14 Aralık · genişleyen katalog

[Ufuk, kapsam ve çarpan sınırı](ASTRA_CATALOG_RESULTS.md). Tüm bilinen ürünlerde yaşam döngüsü ile başlangıçlar arası WAPE standart sapması 4,60 puan. 2020 ikinci çeyrek WAPE %40,27. Gelecek yıl ilk kez görülen kodlar sıfır yedekle hesaba katılırsa 2020 yıllık WAPE %35,62.

## 14 Aralık · IA-RISK-07 ve GBP-MIX-08

[Karşılaştırmalar](ASTRA_TIMING_RESULTS.md). Iowa kısıtlı karışımı üç yılda da life WAPE'sini azalttı. Bilinenlerde mutlak %30 sınırı 2/3, 2020 ikinci çeyrek WAPE %39,60. GBP ortak kantilinde sıfır satışlı aylara düşen hata azalırken pozitif satışlı aylardaki hata arttı. Tek yıllık GBP örneklemesi zaman istikrarını göstermez.

## [GBP-BULK-09 ve DC-OPEN-10](ASTRA_BULK_RESULTS.md) · 14 Aralık 2026

GBP ürün kaybı üç ufuk grubunda da var. DataCo 7/13 kazanım, 11/13 eşik geçişi, en kötü %57,94. Pencereler bağımlı. Son başlangıçta geçmiş ürünlerin tümü son üç hedef ayda kayıtsız.

[IA-FAMILY-11](ASTRA_FAMILY_RESULTS.md) · Iowa 2018–2020 geliştirme. iowa/catalog/family/29bc475854e15887. Karma kayıpta ek ürün WAPE %47,03, risk_mix %45,51. RMSE koruması sağlanmadı. Ret. 2013 iç başlangıçlarında sonradan belirlenen grup yerine o gün bilinen tüm kodlar alındı. 2021 kapalı.

## [Iowa 12–16 · 14 Aralık 2026](ASTRA_RECURRENCE_RESULTS.md)

Yıllar %21,16 / %23,64 / %31,29. Ürün örneklemeli fark aralığı [−1,743, −1,045] puan. En kötü ay Nisan 2020 %47,88. Düzenli ürünlerde nominal %80 aralığın 2020 kapsaması %68,93.

## [IA-LOCK-17 · 14 Aralık 2026](ASTRA_2021_RESULTS.md)

2021 aday WAPE %33,80. 7–12 ay %36,71. Ürün bootstrap fark aralığı [−0,553, +1,433] puan. Tek yıl istikrar kanıtlamaz.

## [Iowa 18–20 · 14 Aralık 2026](ASTRA_ANNUAL_RESULTS.md)

price3 üç Ocak başlangıcının ikisinde hedefi sağladı. Ocak dışında repeat_tw karşısında 2/9 iyileşme, WAPE farkı +0,038 puan. Örtüşme var.

## [Iowa 21–22 · 14 Aralık 2026](ASTRA_ADOPTION_RESULTS.md)

İki aday da üç başlangıçta yeni kodlarda risk_mix karşısında kaybetti. 2020 diğer ürünler değişmezse yeni kod hatası sıfırken bile %30,275 WAPE.

## [Iowa 23–25 · 14 Aralık 2026](ASTRA_PULSE_RESULTS.md)

Üç aday da %30 sınırını 2/3 dönemde geçti. Gün ve tatil modeli ek kesimlerde 6/9 kazandı ancak birleşik RMSE yükseldi.

## [Iowa 26–27 · 14 Aralık 2026](ASTRA_QUANTITY_RESULTS.md)

phase ek 9 başlangıçta hem price3 hem repeat_tw karşısında yalnız 5 kez kazandı. RMSE arttı. Ocak kazancı için fark aralığı sıfırı içeriyor.

## 14 Aralık 2026 · 28–30 ve UK MMO

MMO geliştirme 7/8 WAPE geçişi. 2024 ikinci yarı %22,51 ile referans %21,46 gerisinde. Seyrek türlerde MAE +%56,08. Iowa Ocak geçişi 2/3.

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
