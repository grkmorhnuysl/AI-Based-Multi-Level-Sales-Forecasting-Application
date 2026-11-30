# Satış tahmini araştırma ve doğrulama raporu

30 Kasım 2026 · Online Retail II ve ayrı kaynak deneyleri

## Sonuç

Online Retail II’de ürün ve müşteri için %25 WAPE hedefi doğrulanamadı. Şirketin ve ülkenin sabit 12 aylık WAPE’si %11,46 ve %18,91. Mayıs 2011 sonunda üretilen sabit 6 aylık tahminde aynı yöntemler şirket için %5,43, ülke için %12,66 verdi. Bu dönemler bugün tarihsel değerlendirme kanıtıdır. Çalışan uygulama dört kapsamı, GBP cirosunu ve mali yıl tahmini akışını koruyor.

Ayrı bir akademik kaynakta, Dominick’s yulaf kategorisindeki 54 üründe önceden ayrılan 12 aylık USD testi %21,90 WAPE verdi. Aynı gözlemlerde seasonal naive %24,16 verdi. Bu pilot ürün performansının veri kaynağına göre değişebildiğini gösteriyor. Dominick’s dosyasında müşteri kimliği bulunmadığı için kaynak, dört kapsamlı projenin yerine geçemez.

## Sistem ve veri denetimi

- Bağımsız CSV hesabı 1.041.670 satırın pozitif miktar × birim fiyat eşitliğini, dört ondalık GBP ölçeğini ve iptal dışlama kuralını doğruladı. Her kimlik ve ay için şirket, ülke, ürün ve müşteri toplamları uygulamadaki değerlere eşitti. Kapsam toplamları, eksik müşteri kimliklerine ait £3.229.165,39 ayrı sayıldığında şirket toplamına eşitlendi. Kimliksiz ciro, kısmi ay dahil arşiv cirosunun %15,40’ı. Adı bilinen müşterilerin dondurulmuş 395 kişilik kohortu 12 aylık ciroda kendi kapsamının %37,56’sını, 2.403 ürün kohortu aynı dönemde ürün cirosunun %50,11’ini kapsıyor. 12 ayda kohorttaki 330 üründe ve 18 müşteride satış yoktu. Kapsam tüm karşılaştırmalarda korundu. [Kanonik veri sözleşmesi](F02.md) · [Canlı aylık uygulama](../../backend/app/monthly_sales.py)
- Kısmi Aralık 2011 hariç 24 tam ay var. Kapanmış kapsanan bir aydaki satış yokluğu sıfırdır. Kapsamı belirsiz ya da kısmi aylarda sıfır, tam ay kanıtı olarak kullanılamaz. Kesim, kimlik ve tam dönem kontrolleri incelendi. Ürün kodu alanında taşıma ve düzeltme gibi kalemler var. Örneğin tanıya ayrılan M ve DOT kodları birlikte £663.373,76 tutuyor. Bu kodlar ana hedefin kapsamından çıkarılmadı.
- WAPE, eşleşen kimlik ve hedef ay çiftlerinde GBP mutlak hatalarının gerçekleşen GBP toplamına bölünmesiyle ayrıca hesaplandı. Yüzdeler aylar arasında ortalanmadı. Sıfır gerçekleşme içeren MAPE ve toplam gerçekleşme sıfırken WAPE gerekçeli null kalıyor. Sistem ölçümü altı aylık F09’un ülke, ürün ve müşteri gözlem sayısını, sıfır sayısını, MAE’sini ve RMSE’sini yeniden üretti. Ülkenin test RMSE’si **£15.256,58**. Teknik rapordaki £6.256,58 yazımı düzeltildi. Daha önce teslim edilmiş PDF bu eski değeri içeriyor. [Değerlendirme kodu](../../backend/app/forecast_metrics.py) · [F09 kanıtı](F09.md) · [Düzeltilen teknik rapor](../FINAL_REPORT.md)
- Demo worker, Online Retail II kimliği ve v1 deney sözleşmesi eşleştiğinde ülke, ürün ve müşteri için kilitli seasonal naive seçiyor. Şirketin altı aylık doğrulaması da seasonal naive’ı tercih ediyor. Canlı model 24 tam ayla yeniden fit ediliyor ve artifact checksum, scope, entity ve mali yıl aralığı kontrollerinden geçiyor. Aralık 2011–Kasım 2012 demo döneminin gerçekleşmeleri bulunmuyor. Canlı tahmin, modele ait geçmiş doğrulama ve tarihsel araştırma hataları farklı sonuçlardır. [F09 seçimi](../../backend/app/f09-selection.json) · [Worker iş akışı](../../backend/app/forecast_jobs.py) · [V1 zamansal sözleşme](../contracts/experiment-v1.json)

### Aralık 2010 kaynak örtüşmesi

İki kaynak sayfanın 1–9 Aralık 2010 kesişiminde aynı işlemsel içeriği taşıyan 22.016 satır çifti doğrulandı. Bir kopyanın toplamı £438.852,65. Bu değer Aralık 2010’un kayıtlı şirket cirosunun %34,76’sı. Canonical v1, kaynak sayfa/satır anahtarını ayrı tuttuğu için iki kopyayı da içeriyor. Veri dosyasını, dönemleri ve kohortu koruyarak yalnız bellekte tek kopya düşüldü ve duyarlılık ölçüldü.

- Kasım 2010 kesimindeki seasonal naive 12 ay WAPE’si bu senaryoda şirkette %11,46 → %7,62, ülkede %18,91 → %15,58, üründe %93,55 → %96,79 ve müşteride %93,25 → %95,60 oldu. Birinci ay şirket hatası %34,60 → %0,24 oldu.
- Mayıs 2011 sonundan üretilen altı aylık seasonal naive sonuçları birebir aynı kaldı. İlgili 12 ay gecikmeli girdiler ve hedefler Aralık 2010’u içermiyor.
- Aralık kaynağının birleştirilme şekli model sıralamasını etkileyebilir. Canonical v2 kararı için önce işlem düzeyinde kaynak eşleme ve muhasebe kuralı doğrulanmalı. Yukarıdaki sayılar duyarlılık tanısıdır. Ana veride kaynak birleştirme kuralı değişmedi. [Örtüşme kaydı](F02.md) · [Duyarlılık kodu](../../backend/app/revenue_system_audit.py)

## Online Retail II performansı

Kümülatif seri-ay WAPE ilk adımdan ilgili adıma kadar mutlak aylık hataları bir araya getirir. Seri toplamı WAPE ise önce her serinin ciro tutarlarını toplar, sonra mutlak hata alır. Aylık eksik ve fazla tahminler ikinci ölçümde birbirini silebilir. Kapsam hedefleri birinci ölçüm ve ay başı karşılaştırmaları üzerinden yorumlandı.

| Kapsam | Araştırma hedefi | Canlı yöntemin tarihsel 12 ay WAPE’si | Uygulamadaki yöntem | Önceki en düşük tarihsel 12 ay aday WAPE’si |
| --- | ---: | ---: | --- | ---: |
| Şirket | <%10 | %11,46 | Seasonal naive | %11,46 |
| Ülke | <%15 | %18,91 | Seasonal naive | %18,91 |
| Ürün | <%25 | %93,55 | Seasonal naive | %70,07 · Pooled medyan |
| Müşteri | <%25 | %93,25 | Seasonal naive | %72,51 · Haftalık faktör ve referans |

Mayıs 2011 sonundan sabit altı ayda ürünün tarihsel en iyi WAPE’si %53,24, müşterininki %65,41. Şirket ve ülke için aynı başlangıçtaki %5,43 ve %12,66 kendi araştırma hedeflerinin altındaydı. Haziran–Kasım 2011’de ay başı ürün referansı %43,08 WAPE verdi. Yakın büyük fatura düzeltmesi %43,073 ve £333,18 RMSE ile küçük kazanım gösterdi. Müşteri ay başı referansı %66,18. Kantil karışımı %66,11 ve yeni rejim karışımı %65,91 verdi. Her iki müşteri adayında kontrol RMSE’si daha yüksekti. [Ay başı](ay-basi-kayan-pencere.md) · [Haftalık faktör](weekly-factor-revenue.md) · [Ağırlıklı kantil](weighted-quantile-revenue.md)

| Kapsam · seasonal naive 12 ay | Gözlem / sıfır | MAE GBP | RMSE GBP | MAPE % | Bias % |
| --- | ---: | ---: | ---: | ---: | ---: |
| Şirket | 12 / 0 | 99.952,69 | 149.415,18 | 11,52 | −5,73 |
| Ülke | 252 / 40 | 7.740,64 | 30.607,43 | Null | −5,04 |
| Ürün | 28.836 / 9.896 | 170,17 | 695,44 | Null | +39,85 |
| Müşteri | 4.740 / 2.240 | 643,25 | 2.125,11 | Null | +20,74 |

### Her tahmin adımı ve kümülatif sonuç

Kasım 2010 kesimi için her hücre adım WAPE’sini ve ilk adımdan itibaren kümülatif seri-ay WAPE’sini içerir. Örneğin şirkette 12. ayın kendi hatası %2,60, 12 ayın birlikte hatası %11,46. Verideki 12 ayın tamamı boyunca aynı başlangıç ve aynı kohort kullanıldı.

| Adım | Şirket adım / kümülatif % | Ülke adım / kümülatif % | Ürün adım / kümülatif % | Müşteri adım / kümülatif % |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 34,60 / 34,60 | 36,84 / 36,84 | 74,88 / 74,88 | 76,83 / 76,83 |
| 2 | 5,59 / 24,34 | 21,98 / 31,55 | 106,13 / 85,75 | 130,70 / 93,51 |
| 3 | 5,67 / 20,39 | 18,61 / 28,81 | 102,94 / 89,45 | 98,14 / 94,55 |
| 4 | 16,15 / 19,44 | 26,70 / 28,33 | 111,15 / 94,38 | 98,86 / 96,43 |
| 5 | 26,72 / 20,49 | 32,37 / 28,90 | 113,84 / 97,26 | 163,34 / 103,20 |
| 6 | 14,36 / 19,44 | 18,95 / 27,19 | 83,85 / 95,15 | 78,26 / 98,76 |
| 7 | 1,24 / 16,81 | 11,09 / 24,86 | 111,13 / 97,10 | 84,30 / 96,62 |
| 8 | 9,53 / 15,93 | 12,21 / 23,35 | 92,83 / 96,63 | 93,49 / 96,25 |
| 9 | 8,15 / 15,06 | 12,09 / 22,08 | 99,28 / 96,89 | 112,12 / 98,07 |
| 10 | 12,68 / 14,74 | 18,02 / 21,53 | 91,63 / 96,31 | 79,05 / 95,60 |
| 11 | 0,91 / 12,95 | 16,35 / 20,86 | 99,84 / 96,66 | 88,75 / 94,74 |
| 12 | 2,60 / 11,46 | 7,37 / 18,91 | 71,47 / 93,55 | 81,76 / 93,25 |

Seri toplamları üzerinden ayrı 12 aylık WAPE şirket %5,73, ülke %8,27, ürün %63,78 ve müşteri %40,32. Bu değerler aylık performans hedeflerini karşılamış sayılmaz. Denetim çıktısı her adım, kümülatif aralık ve yöntem için MAE, RMSE, MAPE gerekçesi, bias, gözlem ve sıfır sayısını içerir.

### Tarihsel adayların her ufuktaki performansı

Aynı Kasım 2010 başlangıcına ait ürün ve müşteri 12 ay adayları yeniden üretildi. Ürün pooled medyanının 12 aylık MAE’si £127,46, RMSE’si £538,19 ve bias’ı +%1,66. Müşteride haftalık faktör karışımının MAE’si £500,19, RMSE’si £1.780,35 ve bias’ı −%26,05. İki yöntemde de sıfır satışlar nedeniyle MAPE null.

| Adım | Ürün pooled medyan adım / kümülatif % | Müşteri haftalık faktör adım / kümülatif % |
| ---: | ---: | ---: |
| 1 | 58,03 / 58,03 | 74,26 / 74,26 |
| 2 | 71,73 / 62,80 | 80,99 / 76,34 |
| 3 | 77,13 / 65,88 | 77,97 / 76,71 |
| 4 | 62,99 / 65,23 | 61,63 / 73,63 |
| 5 | 85,52 / 68,23 | 101,97 / 76,87 |
| 6 | 68,54 / 68,28 | 61,23 / 74,08 |
| 7 | 77,00 / 69,34 | 69,10 / 73,35 |
| 8 | 73,61 / 69,81 | 75,38 / 73,59 |
| 9 | 76,35 / 70,45 | 82,68 / 74,63 |
| 10 | 64,87 / 69,83 | 66,67 / 73,60 |
| 11 | 71,30 / 69,98 | 78,29 / 74,19 |
| 12 | 70,74 / 70,07 | 59,59 / 72,51 |

## Model deneyleri ve hata nedenleri

- **Naive, seasonal naive ve medyan.** Bir yıl önceki aynı ay şirket ve ülke bazında daha iyi kaldı. Tek ürün ve müşteri serilerinde sıfır ayların ve geçmiş ay sıçramalarının tek tek tekrar edilmesi hatayı büyüttü. Aktif medyan ve pooled medyan iki kapsamda da 12 aylık hatayı azalttı. İlk sabit tahmin, sonradan gerçekleşen Eylül veya Kasım hareketine göre güncellenmez. [Mevsimsel karşılaştırma](seasonal-shrinkage.md) · [Pooled medyan](pooled-absolute-revenue.md)
- **XGBoost, CatBoost ve mutlak kayıp.** F09’un XGBoost adayları üç kapsamda doğrulama baseline’ını geçemedi. Stok hareketi, alıcı bağlantısı ve geçmiş fatura girdileriyle ay başı ürün tahmini ilerledi. GBP ağırlıklı mutlak kayıp, ay başındaki RMSE kazanımını güvenilir biçimde tekrarlamadı. İlk sabit 12 ay ürün medyanı %67,94 fazla ciro verdi. Önceki toplam korunduğunda müşteri 6 ay hatası %66,69’dan %65,41’e düştü. Aynı yöntem önceki 6 ayda kazanımı tekrarlamadı. [F09](F09.md) · [Kantil deneyi](weighted-quantile-revenue.md) · [CatBoost ve ay başı](ay-basi-kayan-pencere.md)
- **RFM, hurdle ve kesintili talep.** RFM modeli müşteri-ay satış olasılığını ortalama %73,4 tahmin etti. Gerçek oran %52,7 idi. TSB, SBA ve yenileme yöntemleri seyrek satışın bazı bileşenlerini yakaladı. Müşteride satışlı gün sayısı iyileşirken toplam ciro eksik ve tekil tutar hatası yüksek kaldı. Satış oluşumu ile gerçekleşen alışveriş tutarı ayrı belirsizlikler. [RFM ve hurdle](customer-rfm-hurdle.md) · [Yenileme modeli](renewal-revenue.md) · [Pozitif tutar](sale-day-value-research.md)
- **Sepet, alıcı–ürün bağlantıları ve aykırı işlemler.** Kendi geçmişinin iki katını aşan sıçramalar ürün satırlarının %10,39’u ve müşteri satırlarının %7,03’ü. Referans mutlak hatasının yaklaşık %29–30’unu oluşturuyorlar. Fatura hareketinde ürün sıçramalarının %74,87’sinde fatura adedi baskın. Müşteri sıçramalarının %75,08’inde tek fatura, o ayın cirosunun en az yarısını taşıdı. Ürünlerde gerçekleşen miktar geçmiş fiyatla değerlendiğinde %17,35 WAPE çıktı. Bu tanı, gelecek satış adetlerini kullanır ve tahmin tarihinde uygulanamaz. Elde tarihi onaylı açık sipariş, stok, kampanya veya sözleşme arşivi yok. [Fatura analizi](invoice-revenue-research.md) · [Alıcı–ürün analizi](counterpart-revenue.md) · [Adet duyarlılığı](ay-basi-kayan-pencere.md) · [Tahmin tarihindeki özellikler](../contracts/feature-availability-v1.json)
- **Haftalık ortak faktör ve gizli rejim.** Yıllık harmonik ve haftalık faktörler ürünün ikinci sabit 6 ay tahminini %53,24’e indirdi. Yeni rejim modeli, kapanmış haftalarda satış yapılan günleri iki kalıcı durumla modelliyor. Geçişleri kapsam içinde paylaşıyor, tutarı duruma göre küçültüyor ve ayın haftalarla kesişiminden satışlı günlerin dağılımını çıkarıyor. Üründe en iyi yeni sabit 6 ay %54,22 WAPE ve £493,16 RMSE. Haftalık mevsimle birleştirildiğinde müşteri sabit 12 ay %75,01 ve −%32,91 bias verdi. Müşteri ay başı %65,91 adayı £1.933,30 RMSE ile £1.924,78 referansın gerisinde kaldı. Durum değişiklikleri tek başına ciro sıçramasını açıklamadı. [Rejim kodu](../../backend/app/activity_regime_revenue.py) · [Kesim testi](../../backend/tests/test_activity_regime_revenue.py) · [Haftalık faktör](weekly-factor-revenue.md) · [Gizli Markov modelleri](https://doi.org/10.1109/5.18626) · [Kesintili talep ve ürün kaybı](https://doi.org/10.1016/j.ejor.2011.05.018)
- **Uzlaştırma, olasılık ve aktarım.** Alt kırılım toplamını başka tahminle eşitlemek toplam hatayı düşürebilir. Aynı veri üzerinde iki adayın sıralamasının tutarlı kalması, ürün/müşteri hatasının düştüğü anlamına gelmez. Tarihsel aralık denemeleri ve toplam uzlaştırma çalışmaları saklandı. ABD mağaza veya panel verisinin ileri yıllarından bir modeli 2010’daki İngiltere perakendecisine taşıyarak bağımsız başarı iddia edilmedi. [Uzlaştırma kodu](../../backend/app/backtest_reconciliation.py) · [Aralık kodu](../../backend/app/backtest_intervals.py) · [WAPE ve medyan](https://robjhyndman.com/hyndsight/wape.html)

24 tam ay, tek bir mevsim döngüsünü eğitimde tutup bir yıl daha izlemeye yetiyor. Yıllık protokol en az 12 ay eğitim, 12 ay doğrulama ve 12 ay bağımsız test gerektiriyor. Önceki ay tek tek güncellenen modeller hedef aya ait satış kullanmadı. Ay içinde ilk 21 günün gerçekleşmelerini kullanan yöntem, ayrı bir tahmin görevidir. Tarihsel yüksek hata ve kaynağın kısa olması, %25’i genelleyen bir UCI modeli için güçlü kanıt sunmuyor. Tüm olası modeller için matematiksel alt sınır çıkarılamaz. [Dönem ve yayın koşulları](../decisions/D01-evaluation-policy.md)

## Alternatif veriler

| Kaynak | Doğrulanan veri | Karar |
| --- | --- | --- |
| Dominick’s Oatmeal | 49 ardışık ayda her haftanın bitişi gözlendi. Gerçek UPC-mağaza hareketi, fiyat, adet ve paket sayısı. Akademik araştırma kullanımı | 54 dondurulmuş üründe ayrılmış proje testi. Tek kategoride USD. Kimlikli müşteri yok. [Chicago Booth](https://kiltsdata.chicagobooth.edu/docs/datasets/dominicks-scanner/) |
| Open e-commerce 1.0 | Ocak 2018–Ekim 2022 güvenli dönem, fiyat, miktar, ASIN, hane kimliği ve eyalet, CC0 | Ayrılmış 12 ayda ürün %150,96 → %92,76, müşteri %88,21 → %66,83. Ürün kapsaması %8,80 ve bias −%80,34. Müşteri kapsaması %94,19. Katılımcı harcamaları perakendecinin cirosu olarak kullanılmadı. [Deney](open-ecommerce-annual-research.md) · [Kaynak](https://doi.org/10.1038/s41597-024-03329-6) |
| DataCo v5 | CC BY 4.0, 180.519 satır, 65.752 sipariş, Ocak 2015–Ocak 2018. Sipariş ürün ve müşteri kimlikleri ile fiyat × adet hesabı eşleşti. COMPLETE/CLOSED kayıtlarında 154 ülke, 118 ürün, 14.543 müşteri | İlk 12 ay kuralında 54 ürün, bir müşteri, sıfır ülke uygun. Son dört ayın satır sayısı aylık 2.055–2.255, önceki aylarda 4.729–5.398. Düşüşün sebebi arşivde açıklanmıyor. Dört kapsam için eğitimden elendi. [Mendeley](https://doi.org/10.17632/8gx2fvg2k6.5) |
| B2B-Parts-Rec | Altı yıl, 285.919 sipariş, 219 kurumsal müşteri, ürün, anonim tarih, bölge ve birim fiyat | Yayımlanan şemada miktar ve gerçekleşmiş satır cirosu yok. Sipariş tekrarını incelemeye uygun, ciro tahmini için indirip model çalıştırılmadı. [Zenodo](https://doi.org/10.5281/zenodo.19492687) · [Yazarların şeması](https://github.com/Infraste03/B2B-Parts-Rec) |
| M5 | Walmart mağaza-ürün adedi, mağaza, eyalet, haftalık fiyat ve takvim, müşteri kimliği yok | Önceki yıllık adet deneyi ve miktar sonuçları korundu. GBP ciro veya tekil müşteri kanıtı olarak kullanılmadı. [Yerel deney](m5-annual-quantity.md) · [Orijinal makale](https://doi.org/10.1016/j.ijforecast.2021.11.013) |
| Dunnhumby, ARHyMST ve XYZ Print | İlk ikisi kısa hane veya sepet işlemleri, XYZ Print 18 aylık anonim gerçek satış | Hiçbiri 48 aylık dört kapsam doğrulaması sunmadı. [Dunnhumby](https://www.dunnhumby.com/source-files/) · [ARHyMST](https://doi.org/10.5281/zenodo.20788609) · [XYZ Print](https://zenodo.org/records/20790646) |
| NielsenIQ ve ISMS/IRI | Uzun mağaza ve hane geçmişi, fiyat ve kampanya, kurumsal lisans/ücret veya erişim koşulları | Lisans alınmadı. Araştırma kaynakları ve kısıtları kaydedildi. [NielsenIQ](https://www.chicagobooth.edu/research/kilts/research-data/nielseniq) · [INFORMS arşivi](https://pubsonline.informs.org/page/mksc/online-databases) |
| Würth ve aynı İngiltere perakendecisi | Dört kapsamı karşılayan açık Würth işlem dosyası doğrulanamadı. UCI Online Retail kısa sürümü aynı 2011 bitiş tarihine sahip | Ek ay veya model girdisi kanıtı bulunamadı. [UCI uzun kaynak](https://archive.ics.uci.edu/dataset/502/online+retail+ii) · [UCI kısa kaynak](https://archive.ics.uci.edu/dataset/352/online+retail) |

Chronos, TimesFM, Moirai ve MOMENT kaynakları ön eğitim verisi ve değerlendirme ayrımı açısından incelendi. Yayımlanan açık benchmarkların bazıları ön eğitim karışımlarında yer alıyor. Belirli model sürümünün aynı satış serisini görmediği doğrulanmadan bir sonuç bağımsız diye sunulamaz. UCI’de bağımsız yeni ay eksikken model ağırlıklarını indirmek ve yeni bir tarama yapmak bu darboğazı çözmez. [Chronos](https://arxiv.org/abs/2403.07815) · [TimesFM](https://arxiv.org/abs/2310.10688) · [Moirai](https://github.com/SalesforceAIResearch/uni2ts/tree/main/project/moirai-1) · [MOMENT](https://moment-timeseries-foundation-model.github.io/)

### Dominick’s 12 aylık ürün testi

Chicago Booth hareket dosyasının kapsamı skorlamadan önce incelendi. 151, 370 ve 371. haftalar yoktu. İlk önerilen pencere bu nedenle model sonucu üretilmeden durdu. En son en az 48 ay kesintisiz kapsama göre geliştirme Eylül 1992–Eylül 1994, doğrulama Ekim 1994–Eylül 1995, test Ekim 1995–Eylül 1996 olarak sabitlendi. Başlangıçtaki 54 UPC, testte donduruldu ve kategori cirosunun %94,75’ini kapsadı. Ciro, kaynak kitapçığındaki hareket × paket fiyatı / paket adedi formülüyle hesaplandı. Haftalar bitiş ayına yazıldı. Fatura veya günlük ciro çözünürlüğü bulunmuyor. [Ön kayıt](../contracts/dominicks-oatmeal-research.json) · [Kaynak kod kitabı](https://kiltsdata.chicagobooth.edu/docs/datasets/dominicks-scanner/data-manual/)

| Dönem | Yöntem | WAPE % | MAE USD | RMSE USD | Bias % |
| --- | --- | ---: | ---: | ---: | ---: |
| Doğrulama | Seasonal naive | 29,15 | 1.664,02 | 3.048,54 | +7,10 |
| Doğrulama | Son iki yıl ay ortalaması | 30,23 | 1.725,74 | 2.898,71 | +5,03 |
| Doğrulama | Yakın ciro düzeyi ve mevsim | 24,78 | 1.414,41 | 2.566,10 | +2,28 |
| Ayrılmış test | Seasonal naive | 24,16 | 1.372,02 | 2.580,27 | +0,50 |
| Ayrılmış test | Yakın ciro düzeyi ve mevsim | **21,90** | **1.243,89** | **2.193,96** | −5,71 |

Doğrulamadaki eş gözlemlerde son 12 ayla %25,69, son 24 ayla %24,78 WAPE görüldü. Bu, aynı yöntemin tek doğrulama döneminde eğitim geçmişinden faydalandığına dair sınırlı kanıt. Testte göreli MAE kazanımı %9,34. 648 gözlemin 128’i sıfır satış, MAPE null. Seçilen adayın adım WAPE’si sırasıyla %17,11, %30,97, %15,07, %21,47, %18,10, %21,30, %15,88, %21,24, %18,06, %20,27, %31,80 ve %31,17. Aynı ayların kümülatif WAPE’si %17,11, %25,35, %22,01, %21,83, %21,17, %21,19, %20,66, %20,72, %20,55, %20,53, %21,13 ve %21,90. Yıllık eşik geçti. Bazı tekil adımlarda %25 aşıldı.

Kaynak, sözleşme, kod, doğrulama raporu ve kohort hash’leri kilitlendi. Test açma makbuzu ilk skordan önce yazıldı. İkinci açma isteği satışlar okunmadan reddedildi ve önceki test dosyasının hash’i aynı kaldı. Daha önceki Dominick’s mağaza-gıda deneyi ayrı günlük dosya ve Temmuz 1990–Haziran 1993 dönemi kullanmıştı. Yulaf testinin Ekim 1995–Eylül 1996 dönemi hiçbir aday seçimine girmedi. Kaynak kimlikleri ve test sonuçları artık görülmüş dönem siciline işlendi. [Önceki mağaza deneyi](dominicks-usd-holdout.md) · [Ayrılmış pilot](../../backend/app/dominicks_oatmeal_research.py) · [Görülmüş dönemler](../contracts/seen-periods-v2.json)

## Uyum, değişiklikler ve tekrar üretim

Dört kapsamın veri yükleme, doğrulama, veritabanı, API ve arayüzü korunuyor. Yeni tahmin yöntemleri çevrimdışı araştırma araçları. Eklenen 1–12 değerlendirme fonksiyonu mevcut metrikleri değiştirmeden adım, ilk k ay ve seri toplamı sonuçlarını ayrı üretir. RAD v1.1, SDD v1.1 ve UML incelemeleri, yeni kanıt bağlantılarıyla sürdürülüyor. Yeni veri veya USD pilotunu canlıya eklemek için danışman ve kullanıcı onayı, para birimi ve kapsam sözleşmesi incelemesi, bağımsız veri kökeni kaydı ve yeni yayın kanıtı gerekir. [İzlenebilirlik](rad-sdd-izlenebilirlik.md) · [Yayın kararı](D07-release-decision.md)

- **Değişen dosyalar.** `forecast_metrics.py`, `test_forecast_metrics.py`, `renewal_revenue.py` ve `pooled_absolute_revenue.py` adım raporlarını ekliyor. `FINAL_REPORT.md` ülke RMSE yazımını düzeltiyor. `seen-periods-v2.json` yeni pilotun kullanılan dönemini kaydediyor.
- **Eklenen dosyalar.** `revenue_system_audit.py`, `activity_regime_revenue.py`, `test_activity_regime_revenue.py`, `dominicks_oatmeal_research.py`, `profile_dataco_source.py`, `dominicks-oatmeal-research.json` ve bu rapor. Ham satış ve kişisel alanlar Git dışında tutuldu. DataCo dosyası geçici işlenip yalnız anonim özet saklandı.
- **Regresyon.** PostgreSQL 16.16 üzerinde 161 backend ve 9 Chrome uçtan uca testi geçti. Canlı FastAPI, worker ve React senaryosu UC-01–UC-11’i çalıştırdı. Altı Node veri sözleşmesi testi, TypeScript ve Vite derlemesi ile Ruff kontrolleri geçti. Starlette kullanımdan kaldırma ve Vite modül uyarıları görüldü. Windows’un normal geçici dizinindeki yol uzunluğu sorunu kısa dizinle giderildi. Son 36 odaklı test orada geçti.
- **T10 performans.** Asıl 114.180.978 baytlık CSV yerel PostgreSQL’e 41,607 saniyede aktarıldı. API ve DB sayısı 1.041.670, geçersiz satır sayısı sıfır. Eğitim işlerken geçmiş ve kayıtlı tahmin HTTP 200 döndü. 10 ısınma ve 100 ölçümde kayıtlı tahmin p95’i 79,46 ms ve içerik farkı sıfır. Aynı kayıt yeni aktarım ve eğitim sonrası değişmedi. [T10 yöntemi](F11.md)
- **Yedek ve yayın.** Yerel PostgreSQL yedeği ve 8 model dosyası boş DB’ye alındı. Dört farklı kayıtlı tahmin JSON’u birebir döndü. Worker her kapsam için aynı checksum ile 12 noktayı üretti. Docker bu ortamda bulunmadığı için T12’nin Compose akışı tarihsel kanıt olarak duruyor. `check-release.mjs HEAD`, demo manifestinin kaynak revizyonu güncel Git kaynaklarından farklı olduğu için başarısız. [T12 Compose kanıtı](F12.md)
- **Kaynaklar.** 24 mantıksal CPU, 31,6 GiB RAM ve 8 GiB sınıfı RTX 5060 Laptop. Denetim sonunda repo ve yerel araştırma dosyaları 4,10 GiB, mevcut boş disk 151,89 GiB. Ana CSV 114,2 MB. Yeni kaynak arşivi Dominick’s 7,74 MB. DataCo geçici dosyası 95,91 MB. İlk dört kapsam denetimi 13,74 saniyede tamamlandı. Rejim deneyinde koşu içi fit ve tahmin süreleri kaydedilmedi. Python ortamına yeni model kütüphanesi eklenmedi.

### Geçiş ve yayın koşulu

İlk tercih, kimliklerin devamlılığını ve tam dönemleri doğrulayabildiğimiz, tercihen en az 48 aylık tek bir işletme arşivi. Çakışan kaynak satırları, iptal ve iadeler, bilinirlik tarihi, para birimi ve kapsamlar yeni veri sözleşmesinde değerlendirilmeli. Ana dataset’in değiştirilmesi ve üretimde yeni kapsam veya para birimi için kullanıcı ve danışman onayı gerekir. Onaydan sonra aday kaynak önce ayrı aktarılır. Dört kohort ve tarih sınırları sabitlenir, 12 aylık validation ile seçim mühürlenir ve bağımsız test bir kez çalıştırılır. MAE, RMSE, WAPE, sapma ve kapsam kapıları geçen modele yeni ModelVersion atanır. Önceki model ve kayıtlı tahminler geri dönüş için tutulur. [D01 deney ve seçim](../decisions/D01-evaluation-policy.md) · [D07 yayın ve geri dönüş](D07-release-decision.md)

Bugünkü Online Retail II çıktılarında araştırma hedefleri ile üretim kabul kuralları ayrıdır. Ayrılmış yeni ay eksikliği giderilmeden mevcut UCI adaylarının bağımsız yayın doğrulaması kapanmaz.

```powershell
$dir = 'artifacts/evaluations'
$sales = 'data/canonical/online_retail_II.csv'
$profile = 'data/canonical/online_retail_II.profile.json'
$contract = 'docs/contracts/experiment-v1.json'
uv run --project backend --locked --extra forecasting python -m app.revenue_system_audit $sales $profile $contract "$dir/four-scope-audit.json"
uv run --project backend --locked --extra forecasting python -m app.activity_regime_revenue $sales $profile $contract "$dir/selection-repeat-reference.csv" "$dir/control-repeat-reference.csv" "$dir/activity-regime-revenue.json"
uv run --project backend --locked --extra forecasting python -m app.pooled_absolute_revenue $sales $profile $contract "$dir/pooled-absolute-all-horizons.json" --all-horizons
uv run --project backend --locked --extra forecasting python -m app.weekly_factor_revenue $sales $profile $contract "$dir/selection-repeat-reference.csv" "$dir/control-repeat-reference.csv" "$dir/weekly-factor-all-horizons.json" --all-horizons
New-Item -ItemType Directory -Path "$dir/dominicks-reproduction"
uv run --project backend --locked --extra forecasting python -m app.dominicks_oatmeal_research select docs/contracts/dominicks-oatmeal-research.json data/raw/dominicks-oatmeal.zip "$dir/dominicks-reproduction"
```

Yeni çıktı yolları kullanılır. DataCo kaynak özetini yeniden üretmek için resmi Mendeley CSV’si yerel bir geçici dosyaya indirilip `python scripts/profile_dataco_source.py <kaynak> <özet.json>` çalıştırılır. Komut kaynak SHA-256’sını kontrol eder ve kimlikleri çıktıya koymaz.

| Yerel kanıt | SHA-256 |
| --- | --- |
| Dört kapsam denetimi · `four-scope-final.json` | `947a1b5544741f295c2eb55fd27895df9601d5368a35c0da2816821a12c56fb8` |
| Ürün tüm ufuklar · `pooled-absolute-all-horizons.json` | `0f2c5db4eee8dc75f62be029f3a2d029b4c86883a5b4e64c0792ca8299ee5baf` |
| Haftalık tüm ufuklar · `weekly-factor-all-horizons.json` | `5c33f9bda67a4006e3ec537e8abdbbc9450483f05c21cb9d54ea6da8cfb53bd` |
| Rejim · `activity-regime-revenue.json` | `12fa50641d747b44c11fff066a05881053a8a58aa09c464c99e178da0360ab95` |
| DataCo · `dataco-source-profile.json` | `278915f4ca70b44f36f133ba57efe39868ffa9e158de2ae311570c408dbd61f0` |
| Dominick’s tek seferlik test · `test.json` | `3ca9160a5c1e541b4035032dc029759ac164428e30561b83ffb142a46c04df37` |
| T10 · `four-scope-f11.json` | `d826b3ac891df4dc41429147c5386e1ee1ec3b575956c7a6dd41c58aacdea5a7` |
| Yerel yedek doğrulama · `four-scope-native-restore.json` | `79307ed4e457e3db07df2f4e3f91b441150806b8416d5348a050a2865afebbad` |

Dosyalar `artifacts/evaluations` altında yerel araştırma dizinlerinde saklanır. GitHub’a gönderim yapılmadı.
