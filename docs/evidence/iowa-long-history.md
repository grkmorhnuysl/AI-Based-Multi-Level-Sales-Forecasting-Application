# Dördüncü aşama · Beş yıllık toptan satış deneyi

30 Kasım 2026 · Iowa Department of Revenue · USD

2013–2017 eğitimi ve ayrılmış 2018 testinde sabit 12 aylık birleşik WAPE **şirket %5,24, ilçe %12,40, ürün %20,87, müşteri %23,56**. Dört kapsam önceden belirlenen ileri hedefleri geçti. Beş yılın katkısı yönteme göre değişti. İlçe ve ürünün seçilen mevsimsel referansı son yılı kullanırken, bütün yılları kullanan ağırlıklı yöntem daha uzun geçmişle bozuldu.

## Kaynak seçimi ve kapsam

Iowa Data Hub, Ocak 2012’den Ekim 2026’ya kadar Class E lisanslı mağazaların eyaletin toptan içki işletmesinden yaptığı alımları yayımlıyor. Kurum kendisini bu kanalın tek toptancısı olarak tanımlıyor. Kamuya açık katalog ve yıllık dosyalar CC BY 4.0. Birleşik görünümün son yıllarına çalışma verisi olarak erişilmedi. Ocak 2019–Aralık 2023 geliştirme ve Ocak–Aralık 2024 test için altı kapalı yıllık dosya seçildi. Sütunlar resmî sözlük ve gerçek geliştirme satırlarıyla doğrulandı. [Iowa Data Hub](https://data.iowa.gov/catalog/dataset/1051) · [Yayıncı ve lisans](https://catalog.data.gov/dataset/iowa-liquor-sales-january-2012-current) · [Toptan işletme kapsamı](https://revenue.iowa.gov/media/235/download?inline=)

Dört araştırma kapsamı Iowa toptan işletmesi toplamı, **county FIPS** bölgeleri, **item_no** SKU’ları ve **store_no** müşteri mağazalarıdır. Bir marka tedarikçisi veya mağazanın diğer faaliyetleri bu toplamın dışında. Tutarlılık kuralı, eksik ilçe ve kohort dışı satışları da içeren kaynak toplamını ayrı tutar. Hedef **pozitif şişe sayısı olan pozitif sales_dollars tutarının sipariş tarihine göre aylık USD toplamı**. Fatura satırı kimliği doğrulanabilir. Teslim, tahsilat, kayıt revizyon zamanı veya muhasebede tahakkuk tarihi yayımlanan şemada görünmüyor. İlçe alanı araştırma kapsamı olarak kullanıldı. Uygulamanın ülke alanına ilçe kodu aktarılmadı. [Örnek resmî yıl](https://data.iowa.gov/catalog/dataset/1256) · [Sütun sözlüğü](https://idh-be.iowa.gov/api/v1/datasets/1256/columns.json)

- **IRI Marketing Data Set.** 2001–2011 fiyat, promosyon, mağaza satışı ve tüketici paneli, 47 ABD pazarı ve 30 kategori. Akademik erişim ve olası dağıtım ücreti. Mağaza kasası ile tüketici panelinin gözlem kapsamları ayrı olduğundan bir işletmenin tamamı için eşleştirilmiş ciro doğrulanmadı. [INFORMS veri açıklaması](https://pubsonline.informs.org/page/mksc/online-databases) · [Veri makalesi](https://people.duke.edu/~mela/bio/papers/Bronnenberg_Kruger_Mela_2007.pdf)
- **NielsenIQ Kilts.** Tüketici paneli 2004’ten, mağaza taraması 2006’dan başlıyor. Akademik lisanslı ve ücretli erişim. Panel harcaması satıcının bütün satışlarını kapsamıyor. Kurumsal üyelik mümkün olursa kütüphane üzerinden araştırmacı erişimi incelenebilir. [Kilts lisans ve iletişim](https://www.chicagobooth.edu/research/kilts/research-data/nielseniq/pricing) · [Harvard Baker kaynak açıklaması](https://www.library.hbs.edu/databases-cases-and-more/datasets/nielsen-marketing-datasets)
- **Şili elektronik fatura.** Merkez Bankası, 2018’den itibaren kayıtlı şirketlere ait anonim satıcı ve alıcı, adet, fiyat ve toplam bilgisi bildiriyor. Ürün açıklaması standart kimlik değil. Ham veriye akademik erişim izinli, açık yıllık indirme ile karşılanmıyor. Açık ChileCompra alternatifindeki sipariş/teslim/fatura ayrımı üçüncü aşamada ölçüldü. [Merkez Bankası yöntem notu](https://www.bcentral.cl/documents/d/banco-central/minutas-citadas-en-el-ipom-septiembre-2024?download=true) · [Üçüncü aşama örneği](phase3-academic-results.md#chilecompra-ve-alternatif-veri)

Iowa ilk uygun açık kaynak olarak tam geliştirme denetimine alındı. Önceki Dominick’s, BPS ve Open e-commerce testleri tekrar açılmadı. Daha geniş fatura ve sözleşme verileri için araştırmacı başvurusu, ücretli abonelik veya veri sahibiyle iletişim ayrı izin gerektiriyor.

## Geliştirme verisinin kalitesi

2019–2023 arşivleri, 60 tam ay. Arşiv birden çok CSV parçası içerebiliyor. **2020’de 533.380, 2021’de 475.994, 2022’de 394.404** mükerrer satır kimliği vardı. Kaydedilen işlem alanları aynı olan kopyalar ayıklandı. Aynı kimlik ve farklı alan bulunursa işleme kesiliyor. Ayıklanmış kimliklerde yıllar arası çakışma çıkmadı. 2022 ve 2023’te toplam **4.761** negatif tutarlı satır, pozitif brüt tanım dışında. Bütün pozitif satırlarda ürün ve müşteri kodu mevcut. 8.062 pozitif satır ilçe koduna bağlanamadı ve şirket toplamında korundu.

Geliştirme dosyalarında pozitif birim liste fiyatı dolu değildi. Birim gerçekleşen değer `sales_dollars / sales_bottles` ile hesaplandı. Tahminde gelecekteki birim değer kullanılmadı. Fatura olayları, son beş hanelik satır eki kaldırılan kimliğin aynı mağaza ve sipariş gününü göstermesiyle doğrulandı. Çelişkili 2.456 grup yalnız olay ve sepet istatistiğinin dışında bırakıldı. Aynı pozitif ciro satırları aylık hedefe dahil edildi. Yıllık medyan müşteri mağazası fatura sayısı **36–41**, yeterli tekrarı olan mağazalarda fatura başına şişe değişim katsayısının medyanı **0,49–0,58**. [Veri hazırlama](../../scripts/iowa_history_source.py) · [Geliştirme kaynak kaydı](../../artifacts/evaluations/iowa-long-history/development-source.json)

| Geliştirme yılı | Gerçek pozitif satır | Aktif SKU | Aktif mağaza | Toplam milyon USD |
| ---: | ---: | ---: | ---: | ---: |
| 2019 | 2.380.345 | 4.008 | 1.748 | 349,22 |
| 2020 | 2.614.365 | 4.176 | 1.878 | 396,66 |
| 2021 | 2.622.712 | 4.472 | 1.948 | 428,12 |
| 2022 | 2.563.482 | 4.786 | 2.036 | 428,96 |
| 2023 | 2.635.879 | 5.231 | 2.110 | 446,64 |

Beş yılın her birinde satış görülen **2.024 SKU ve 1.468 mağaza** var. 2023’te SKU portföyünde bir önceki yıldan kayıp **%20,85**, ilk kez görülen SKU **%23,93**. Mağaza kaybı **%4,76**, ilk kez görülen mağaza **%8,06**. `İlk kez` bu arşivin 2019 başlangıcından bu yana ilk görünümü ifade eder. 2020 sonu dondurulan kohort 99 ilçe, 2.379 SKU ve 1.666 mağaza. Beş yıllık kohort panelinde sıfır satışlı aylar üründe **%18,87**, müşteride **%11,67**. Aylık şişe miktarının seri başına değişim katsayısı medyanı sırasıyla **0,57** ve **0,44**. Gözlenen aylarda adet ağırlıklı birim gerçekleşen değerin göreli oynaklık medyanı **0,018** ve **0,138**.

Takvim ayına göre tekrarlanan ortalama profiller, geçmiş ciro varyansının medyan olarak şirket **%53,92**, ilçe **%35,26**, SKU **%18,23**, mağaza **%18,90** bölümünü açıklıyor. Bu, geliştirme dönemi betimleyici istatistiğidir. En yüksek cirolu %10, kohort cirosunun ilçede **%65,38**, üründe **%67,69**, müşteride **%58,43** bölümünü alıyor. 2023’te dondurulmuş kohortun eyalet toplamı içindeki kapsaması sırasıyla **%99,97**, **%86,24**, **%85,60**. Yeni ve seyrek serilerin kapsaması tabloya yansıtıldı. [Tam kalite ve doğrulama sonuçları](../../artifacts/evaluations/iowa-long-history/development-scores.json)

## Geliştirme ve deney kilidi

Aynı 2020 sonu kohortu üç ileri doğrulamada ve nihai testte kullanıldı. Modeller 24 ayla 2021’i, 36 ayla 2022’yi, 48 ayla 2023’ü tahmin etti. Yıllık tahminler tek başlangıçtan, 12 ardışık adım için üretildi. Naive, seasonal naive, medyan, çok yıllık takvim medyanı, iki yıl yarı ömürlü mevsimsel ortalama, iş günü düzeltmesi, sabit katsayılı katkısal ETS, driftli mevsimsel ARIMA, TSB ve kısmen ortak mevsim profili değerlendirildi. Katsayılar tarihsel doğrulamaya ek tarama yapılmadan sabitlendi.

Üç doğrulama döneminin birlikte MAE’sinde seasonal naive’a göre en az %5 iyileşme ve RMSE’de gerilememe şartı kondu. Başarı sağlayan yöntemler arasından en düşük MAE seçildi. Şirkette katkısal ETS, ilçe/SKU/mağazada kısmen ortak mevsim profili seçildi. Geliştirme WAPE’leri seasonal naive → seçilen model olarak şirket **%6,56 → %5,83**, ilçe **%11,44 → %10,56**, SKU **%32,94 → %28,98**, mağaza **%30,07 → %26,34**.

12, 24, 36 ve 48 ay eğitim 2023’ün aynı gerçekleşmeleri ve aynı seriler üzerinde karşılaştırıldı. 60 aylık eğitimin aynı dönemle sınanması için ayrı bir yıl gerektiğinden 12–60 ayın tüm tahminleri 2024 erişiminden önce üretildi. Seçilen yöntem, basit mevsimsel referans, kohort kimlikleri, 1–12. adım tahminleri, kod ve değerlendirme sözleşmesi SHA-256 ile mühürlendi. 2024 sonuçları yöntem veya geçmiş uzunluğu seçimi için kullanılmadı. [Deney sözleşmesi](../contracts/iowa-long-history-v1.json) · [Deney kodu](../../scripts/iowa_history_experiment.py) · [Kilit kaydı](../../artifacts/evaluations/iowa-long-history/seal.json)

| Seçilen yöntem, ardışık gelişim tahmini | Şirket WAPE % | İlçe WAPE % | Ürün WAPE % | Müşteri WAPE % |
| --- | ---: | ---: | ---: | ---: |
| 24 ay → 2021 | 7,10 | 11,79 | 31,84 | 27,24 |
| 36 ay → 2022 | 5,85 | 9,66 | 29,12 | 26,97 |
| 48 ay → 2023 | 4,61 | 10,24 | 25,86 | 24,75 |

| 2023 ortak hedef yılı, ağırlıklı mevsimsel ortalama | Şirket WAPE % | İlçe WAPE % | Ürün WAPE % | Müşteri WAPE % |
| --- | ---: | ---: | ---: | ---: |
| 12 ay | 7,14 | 10,87 | 28,98 | 27,29 |
| 24 ay | 6,19 | 10,44 | 29,08 | 27,25 |
| 36 ay | 7,37 | 11,37 | 30,24 | 29,32 |
| 48 ay | 8,21 | 12,00 | 30,83 | 29,68 |

İlk tabloda hedef yıl da değiştiği için hata farkı eğitim süresine tek başına atfedilemez. 2023’te sabit yılda 48 aylık ağırlıklı ortalama bütün kapsamlarda 24 aylık ortalamadan daha yüksek hata verdi. Aynı kurumda aralık, 2019–2022 arasında her yıl zirve ayıydı ve yıllık toplam payı **%9,88–10,28**. 2023’te zirve hazirana kaydı ve aralığın payı **%9,19**. Nisan payı 2019–2022’de **%7,96–8,11**, 2023’te **%7,37**. Eski yılların sabit ağırlıkla taşınması aynı takvim ayının yeni payını kaçırabilir.

Ayrı bir eş yöntem denetiminde, her kaynakta 12 ay geçmiş ve sonraki 12 ay için seasonal naive kullanıldı. Iowa’da 2020’den 2021’e ürün **%35,84**, müşteri **%33,05**. Online Retail II’de Kasım 2010’dan sonraki yıl **%93,55** ve **%93,25**. Iowa 12 aylık ürün panelinde medyan miktar oynaklığı **0,40**, sıfır ürün-ay oranı **%8,57**. Online Retail II’de aynı kapsamın eğitim yılındaki değerleri **1,00** ve **%12,58**. Bu denetim, daha düşük Iowa hatasının beş yıllık eğitim olmadan da görüldüğünü gösteriyor. Tek kurum ve iki ayrı iş yapısı üzerinden B2B için genel nedensel sonuç çıkarılamaz. [Online Retail II karşılaştırması](four-scope-research-report.md#online-retail-ii-performansı) · [Önceki tahmin edilebilirlik analizi](phase2-strategic-results.md#dominicks-farkı-ve-kontrollü-aktarım)

## Beş yıl eğitim ve ayrılmış 2018 testi

2019–2023 profili tamamlandı ve 2024 tahminleri mühürlendi. Yayıncının 2024 CSV ve JSON indirmeleri eksik ZIP akışı döndürdü. En uzun JSON aktarımında katalogdaki 2.590.975 kaydın tamamı ve ZIP sonu bulunmadı. Bir 2024 test skoru hesaplanmadı. Aynı Iowa kaynağından ayrı **2013–2017 geliştirme, 2018 test** penceresi seçildi. Bu değişikliği aktarım hatası belirledi. Öngörülen model ailesi, kohort uygunluğu, metrikler, zaman bölmeleri ve başarı eşikleri korundu. 2019 sonrası işlemler 2018 tahmini eğitimine girmedi. [2018 kataloğu](https://catalog.data.gov/dataset/iowa-liquor-sales-2018) · [2024 kataloğu](https://data.iowa.gov/catalog/dataset/1261) · [2018 deney sözleşmesi](../contracts/iowa-long-history-fallback-v1.json)

Alternatif geliştirme penceresinde **10.915.841** pozitif satır ve **99 ilçe, 1.900 SKU, 1.221 mağaza** dondurulmuş seri var. Yıllık aktif SKU sayısı 2013–2017 sırasıyla **3.358, 3.592, 3.595, 3.723, 3.901**, aktif mağaza **1.274, 1.319, 1.375, 1.462, 1.523**. Beş yılın her birinde aktif **1.564 SKU ve 998 mağaza**. 2017’de SKU yeniliği **%23,10**, kaybı **%22,91**, mağaza yeniliği **%10,51**, kaybı **%6,77**. Dondurulmuş SKU ve mağazalarda sıfır aylar **%23,73 / %11,63**, aylık adet CV medyanı **0,533 / 0,404**, gözlenen ağırlıklı adet başına değer CV medyanı **0,022 / 0,094**. En yüksek cirolu %10 kitlenin payı ilçe **%65,45**, SKU **%68,27**, mağaza **%56,37**. Yaklaşık **146.537** pozitif satır geçerli ilçe kodu taşımıyordu ve şirket cirosuna dahil. Pozitif satırlarda ürün ve mağaza kimliği dolu ve yıllar arası satır kimliği çakışması sıfır. [Erken dönem kaynak profili](../../artifacts/evaluations/iowa-earlier-history/development-source.json) · [Erken dönem geliştirme kanıtı](../../artifacts/evaluations/iowa-earlier-history/development-scores.json)

Eski arşivde fatura kimliği biçimi `S` önekinden `INV-` önekine geçiyor. Yalnız geliştirme arşivlerinde yapılan ek denetim iki biçimi de kapsadı. Mağaza ve gün bilgisiyle doğrulanan fatura sayısı yıl sırasıyla **51.404, 51.988, 58.039, 64.825, 69.703**. Mağaza başına medyan yıllık fatura **45, 39, 43, 44, 46**. Yeterli tekrar içeren mağazalarda fatura başına şişe CV medyanı yıllara göre **0,39–0,52**. Kimlik biçimi ve olay sayısı incelemesi, daha önce mühürlenen tahminlere dahil edilmedi. [Fatura biçim denetimi](../../scripts/iowa_invoice_format_audit.py) · [Geliştirme kanıtı](../../artifacts/evaluations/iowa-earlier-history/development-invoice-formats.json)

İlk üç kronolojik doğrulamanın birlikte WAPE’sinde seçilen model şirkette **%4,66** (seasonal naive **%5,97**), ilçede **%11,94**, SKU’da **%22,10**, müşteride **%25,44** (seasonal naive **%28,03**). İlçe ve SKU’da mevsimsel referans seçildi. Şirkette driftli mevsimsel ARIMA, müşteride kısmen ortak mevsim profili. 24/36/48 aylık eğitimle tahmin edilen tekil doğrulama yılları aşağıda.

| Eğitim ve hedef | Şirket WAPE % | İlçe WAPE % | Ürün WAPE % | Müşteri WAPE % |
| --- | ---: | ---: | ---: | ---: |
| 24 ay → 2015 | 5,43 | 11,64 | 24,49 | 27,56 |
| 36 ay → 2016 | 3,92 | 11,38 | 21,58 | 24,63 |
| 48 ay → 2017 | 4,66 | 12,73 | 20,33 | 24,14 |

Yalnız bu üç geliştirme yılına dayanarak, en yüksek yıllık WAPE’yi bir sonraki 5 yüzde puana yuvarlayan kaynak bazlı öneri şirket **%10**, ilçe **%15**, SKU **%25** ve müşteri **%30**. Ay bazlı öneriler de aynı kuralla yazıldı. Bu öneri, 2018 test açma kaydından önce diske yazıldı ve önceden mühürlenen kabul eşiklerinden ayrı tutuldu. Üç yıllık örnek, sektör standardı çıkarmaya yetmiyor. [Yalnız geliştirmeden türetilen eşikler](../../artifacts/evaluations/iowa-earlier-history/development-target-proposal.json)

Kohortlar, yöntemler, 12–60 ay eğitimli karşılaştırma tahminleri, kod ve sözleşme **30 Kasım 2026 04.37.01 TSİ** itibarıyla donduruldu. 2018 işlemleri resmî arşivden daha sonra alındı. Test açma makbuzu **04.38.19 TSİ**. İndirilen **2.355.558** satır yayıncının toplamıyla birebir eşleşti. İlk 60 ayla seçilen yöntemler bir kez eğitildi ve 2018 için 12 ayın tamamı tek tarihten üretildi. Test ayında yeniden eğitim veya gerçekleşmelerden özellik alma yapılmadı. Pozitif değerlendirme hedefi **2.355.057** satır ve **$334.216.483,43**. Eksik ilçe kodlu 1.693 satırın **$424.440,08** tutarı şirket toplamında kaldı. [Kilit ve yöntemler](../../artifacts/evaluations/iowa-earlier-history/seal.json) · [Tek açma makbuzu](../../artifacts/evaluations/iowa-earlier-history/test-opening.json) · [Bağımsız test sonuçları](../../artifacts/evaluations/iowa-earlier-history/test-scores.json)

### 2018 adım WAPE

| Tahmin ayı | Şirket % | İlçe % | Ürün % | Müşteri % |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 6,03 | 13,91 | 20,03 | 22,16 |
| 2 | 6,13 | 9,76 | 18,78 | 20,67 |
| 3 | 5,31 | 10,30 | 20,25 | 21,83 |
| 4 | 7,11 | 15,21 | 20,78 | 21,56 |
| 5 | 2,58 | 13,97 | 18,21 | 25,33 |
| 6 | 4,30 | 7,72 | 21,56 | 19,16 |
| 7 | 0,69 | 12,24 | 23,77 | 23,09 |
| 8 | 5,52 | 12,67 | 22,95 | 24,27 |
| 9 | 7,71 | 10,44 | 23,59 | 26,66 |
| 10 | 7,67 | 15,27 | 20,76 | 26,91 |
| 11 | 2,57 | 11,43 | 18,75 | 25,42 |
| 12 | 7,04 | 14,14 | 21,15 | 24,05 |
| **12 ay birleşik WAPE** | **5,24** | **12,40** | **20,87** | **23,56** |

### İlk h ayın aylık seri hataları birlikte

| h | Şirket % | İlçe % | Ürün % | Müşteri % |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 6,03 | 13,91 | 20,03 | 22,16 |
| 2 | 6,08 | 11,82 | 19,40 | 21,41 |
| 3 | 5,81 | 11,28 | 19,70 | 21,56 |
| 4 | 6,16 | 12,35 | 19,99 | 21,56 |
| 5 | 5,31 | 12,74 | 19,57 | 22,46 |
| 6 | 5,12 | 11,81 | 19,93 | 21,85 |
| 7 | 4,48 | 11,87 | 20,48 | 22,03 |
| 8 | 4,63 | 11,99 | 20,83 | 22,35 |
| 9 | 4,94 | 11,83 | 21,10 | 22,78 |
| 10 | 5,29 | 12,27 | 21,06 | 23,30 |
| 11 | 5,03 | 12,19 | 20,84 | 23,51 |
| 12 | 5,24 | 12,40 | 20,87 | 23,56 |

### İlk h ayın seri toplam cirosu

| h | Şirket % | İlçe % | Ürün % | Müşteri % |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 6,03 | 13,91 | 20,03 | 22,16 |
| 2 | 0,08 | 9,08 | 14,89 | 16,60 |
| 3 | 1,93 | 7,00 | 13,29 | 14,57 |
| 4 | 0,52 | 8,40 | 12,30 | 13,83 |
| 5 | 1,01 | 8,80 | 11,45 | 14,03 |
| 6 | 0,03 | 7,38 | 11,25 | 12,87 |
| 7 | 0,07 | 7,04 | 11,57 | 12,43 |
| 8 | 0,73 | 7,46 | 11,08 | 12,48 |
| 9 | 0,12 | 6,69 | 10,53 | 12,21 |
| 10 | 0,88 | 7,55 | 10,45 | 12,82 |
| 11 | 1,04 | 7,50 | 10,32 | 13,02 |
| 12 | 1,67 | 7,93 | 10,32 | 12,77 |

### Hata, kapsama ve hedef kararı

| Kapsam | Seasonal naive WAPE % | Seçilen WAPE % | MAE USD | RMSE USD | MAPE % | Bias % | Test cirosunda kapsama % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Şirket | 6,54 | 5,24 | 1.459.583,42 | 1.608.806,72 | 5,22 | −1,67 | 100,00 |
| İlçe | 12,40 | 12,40 | 34.830,47 | 94.981,99 | 18,92 | −7,65 | 99,87 |
| Ürün | 20,87 | 20,87 | 2.629,33 | 12.228,44 | Tanımsız | −2,93 | 85,93 |
| Müşteri | 25,17 | 23,56 | 4.453,00 | 12.619,02 | Tanımsız | −2,89 | 82,85 |

Ürün ve müşteri için MAPE sırasıyla **7.828** ve **3.301** sıfır seri-ay nedeniyle tanımsız. Önceden kaydedilen gerçekçi ve ileri 12 aylık WAPE eşikleri dört kapsamda da sağlandı. Dört kapsamın her birinde **12 ayın 12’si** başlangıç adım sınırının altında kaldı. Şirket ve müşteri seçilen yöntemleri testte seasonal naive’a göre MAE’yi **%19,85** ve **%6,36** düşürdü, RMSE de gerilemedi. İlçe ve ürün için seasonal naive sonuçları aynı referansın performansı. Ürün ve müşteri kohortları sırasıyla 2018 eyalet toplamının **%85,93** ve **%82,85** bölümünü kapsıyor. Eyalet toplamı kendi bağımsız kapsamında tüm pozitif satışları içeriyor.

Şirkette en iyi ay **Temmuz %0,69**, en kötü **Eylül %7,71**. Eylül cirosu **$23,80 milyon** ile aylık medyanın **$27,39 milyon** altında. Mutlak hata **$1,83 milyon** ve eylül tahmini yüksek. İlçede en iyi **Haziran %7,72**, en kötü **Ekim %15,27**. Ekim gerçekleşeni medyandan yüksek olsa da mutlak hata **$5,28 milyon**, aylık medyan hata **$3,24 milyon**. İlçe toplamı **%12,68** eksik tahmin edildi. Üründe en iyi **Mayıs %18,21**, en kötü **Temmuz %23,77**. Temmuz toplam bias’ı **−%0,26**, mutlak hata **$5,39 milyon**. Dolayısıyla SKU’lar arası fazla ve eksik tahminler toplamda birbirini büyük ölçüde örtüyor. Müşteride en iyi **Haziran %19,16**, en kötü **Ekim %26,91**. Ekim müşterilerinde mutlak hata **$7,69 milyon**, aylık medyan **$5,09 milyon**, bias **−%7,93**. Bu ikinci eylül ve ekim değerlendirmesinde gözlenen payda, mutlak hata ve sapma ayrıştırıldı. Teslim tarihi, kampanya planı veya kayıt revizyonu olmadığı için bu aylara nedensel etiket verilmedi.

### 12, 24, 36, 48 ve 60 aylık geçmişin etkisi

Aşağıdaki 2018 değerlerinde her satır aynı ayları, serileri ve hedefi kullanır. İlk tablo önceden seçilen yöntem ailesini sabit tutar. İlçe ve üründe seçilen seasonal naive yalnızca son takvim yılındaki değerleri kullandığından önceki yılları eklemek bu modele bilgi sağlamaz.

| Eğitim ayı | Şirket WAPE % | İlçe WAPE % | Ürün WAPE % | Müşteri WAPE % |
| ---: | ---: | ---: | ---: | ---: |
| 12 | 6,54 | 12,40 | 20,87 | 21,90 |
| 24 | 5,19 | 12,40 | 20,87 | 22,40 |
| 36 | 5,19 | 12,40 | 20,87 | 22,94 |
| 48 | 5,21 | 12,40 | 20,87 | 23,39 |
| 60 | 5,24 | 12,40 | 20,87 | 23,56 |

İki yıllık yarı ömürlü mevsimsel ortalama, denenen her ek yılı gerçekten kullanıyor. Bu ortak yöntemde daha eski verilerin ağırlığı düşse de bütün kapsamlarda 60 ay, 12 aya göre daha yüksek WAPE verdi. İkinci tablodaki uzunluklar da test öncesi hesaplanıp mühürlendi.

| Eğitim ayı | Şirket WAPE % | İlçe WAPE % | Ürün WAPE % | Müşteri WAPE % |
| ---: | ---: | ---: | ---: | ---: |
| 12 | 6,54 | 12,40 | 20,87 | 25,17 |
| 24 | 8,43 | 13,70 | 21,99 | 25,22 |
| 36 | 9,89 | 14,24 | 23,82 | 26,31 |
| 48 | 11,13 | 14,81 | 25,42 | 27,72 |
| 60 | 11,91 | 15,36 | 26,47 | 28,74 |

2017 ortak geliştirme yılında bu ağırlıklı yöntemin 12/24/36/48 ay WAPE’si şirkette **6,10 / 7,27 / 8,53 / 9,73**, ilçede **12,73 / 11,75 / 12,30 / 12,67**, üründe **20,33 / 21,70 / 23,99 / 25,30**, müşteride **26,04 / 25,92 / 27,78 / 28,90**. 2013–2017 şirket yıllık cirosu yaklaşık **$258,10 milyondan $314,53 milyona** yükseldi. Ağırlıklı ortalamanın eski düşük satış düzeylerini taşıması ile değişen portföy etkisi olası açıklamalar. Drift ekleyen şirket modelinde 36 ve 60 ayın farkı yalnız **0,05 yüzde puanı**. Müşteri modelinde 12 ay bu testte 60 aydan **1,67 puan** iyi. Bu bulgular yeni veri ve ileri tarih doğrulaması için hipotez sağlar. 2018 görülmüş olduğundan 12 veya 36 ayı 2018’e bakarak seçip aynı yılı tekrar bağımsız saymak geçerli olmaz.

2013–2017 serilerinde takvim ayı, şirketin geçmiş aylık varyansının **%62,16** bölümünü açıklıyor. Kohort medyanı ilçede **%46,53**, üründe **%20,58**, müşteride **%23,53**. Aralık 2014–2017 döneminde dört kez yılın zirvesi. Aralık payı beş yılda **%9,98–11,32**. Bölge ve şirket için takvim sinyali SKU ile mağazadan daha belirgin, ancak yöntem ve satış düzeyi ayarı geçmiş uzunluğu kadar önemli.

## Online Retail II’de Nisan 2011 sıçraması

Kasım 2010 tahmin başlangıcı için kullanıcının verdiği dört tarihsel yöntem yeniden okundu. Canonical şirket gerçekleşmesi mevcut metriklerle penny düzeyinde eşleşti. Aşağıdaki mutlak hata her kapsamın kendi seri toplamıdır.

| Kapsam | Mart WAPE % | Nisan WAPE % | Mart → Nisan gerçekleşen GBP | Mart → Nisan mutlak hata GBP | Nisan bias % | Kasım WAPE % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Şirket | 16,75 | 21,56 | 717.639 → 537.809 | 120.220 → 115.934 | +21,56 | 2,84 |
| Ülke | 27,23 | 27,18 | 713.601 → 519.131 | 194.348 → 141.100 | +25,29 | 7,57 |
| Ürün | 62,99 | 85,52 | 422.467 → 323.157 | 266.120 → 276.349 | +36,31 | 70,74 |
| Müşteri | 61,63 | 101,97 | 218.236 → 137.743 | 134.510 → 140.450 | +24,06 | 59,59 |

Marttan nisana müşteri mutlak hatası yaklaşık **%4,4** arttı, gerçekleşen kohort cirosu **%36,9** düştü. Ürün mutlak hatası yaklaşık **%3,8** arttı ve payda **%23,5** azaldı. Kasımın daha düşük WAPE’sine karşın mutlak hata ürün ve müşteride nisandan daha yüksekti. Nisan hatası, varsayımsal olarak kasım paydasına bölünürse ürün **%42,65**, müşteri **%37,49**. Bunlar paydanın etkisini görünür kılan tanılardır. Resmî WAPE yukarıdaki kendi ay cirosuyla hesaplandı.

Nisan 2010’dan Nisan 2011’e şirkette brüt satış **£681.529 → £537.809**. Fatura olayı **1.462 → 1.246**, fatura başına adet **251,85 → 247,85**, gerçekleşen adet başına değer **£1,85 → £1,74**. Üç bileşenin birlikte çarpımı düşüşü açıklıyor. En büyük beş faturanın toplam ciro payı Mart 2011’de **%10,52**, Nisan’da **%7,27**, Kasım’da **%8,66**. Nisan düşüşünü tek bir büyük faturanın yarattığına dair kanıt yok. Martta alışveriş yapan 670 tanımlı müşteri Nisan’da görünmedi. Nisan’da görünen 552 müşteri de Martta yoktu. Bu gözlem kalıcı kayıp ölçümü sağlamıyor.

İngiltere’de Nisan 2011’de üç tatil günü, 22 ve 25 Nisan Paskalya tatilleri ve 29 Nisan kraliyet düğünü vardı. Canonical Birleşik Krallık cirosunda üçünde de pozitif satır bulunmadı. Nisan 2010’da iki tarihli tatil için de aynı durum gözlendi. Nisan 2011’de pozitif Birleşik Krallık satış günü **21**, Nisan 2010’da **23**, Mart 2011’de **27**. Tarihli tatil ve çalışma günü bilgisi gelecekte denenebilir, iki Nisan örneği ayrı bir tatil etkisi katsayısı için yeterli değil. Önceki ham veri örtüşmesi Aralık 2010’a aitti. [Tatil takvimi](https://committees.bolsover.gov.uk/Data/Joint%20ICT%20Committee/20181112/Agenda/report21155.pdf) · [Aylık tanı verisi](../../artifacts/evaluations/goal-academic/retail-april-diagnostics.json) · [Ham örtüşme çalışması](phase2-strategic-results.md#kaynak-örtüşmesi-ve-veri-kalitesi)

Bir önceki Online Retail II çalışmasında Kasım 2010 sabit 12 ay için müşteri **%72,51 → %71,92**, ikinci kayan ay başı döneminde müşteri **%66,18 → %65,83**. Bu kazanımlar ayrı döneme taşınmadığı için araştırma sonucu. Ürün tarihsel 12 ay **%70,07**. Iowa başka satış yapısı, ayrı para birimi, ayrı işletme ve dondurulmuş kohort içerir. UCI rakamları Iowa’da model kabul referansı olarak kullanılmadı. [Önceki çalışma](phase4-mixture-revenue.md)

## Denetim, maliyet ve akademik kullanım

2018 testinin yayıncı satır sayısı, 12 takvim ayı, arşiv hash’i, kayıtlı tahmin ve kod hash’leri, bütün geçmiş uzunluklarında eş kohort ve eş gerçekleşen ciro kontrol edildi. Rapora aktarılan **144 WAPE değeri** makine çıktısıyla eşleşti. Sayısal metrik uygulaması sentetik bir örnekte projenin mevcut uygulamasıyla **36 metrik bloğunda** eşleşti. İkinci test açma çağrısı, kaynak okunmadan reddedildi ve sonuç dosyasının hash’i değişmedi. Testin SHA-256 değeri `52f9d58904d8a663184b6c89bf878e46d906ab0df37e8345e5ed069bc10c4e4c`. 2018 ve geliştirme yılları görülmüş dönem kaydında. [Görülmüş dönemler](../contracts/seen-periods-v2.json)

Donanım 24 mantıksal CPU ve 31,61 GiB RAM. Model deneyleri CPU’da çalıştı. 2019–2023 arşivleri **2,98 GB**, 2013–2018 arşivleri **2,74 GB**. Birincisinin veri hazırlığı **151,21 s**, ikincisinin geliştirme hazırlığı **121,44 s**. Model seçimi, tüm sabit tahminler ve mühürleme sırasıyla **1,31 s** ve **1,90 s**. İkinci pencerenin bir kerelik test işlemi **24,95 s**. 2024 için toplam **2,73 GB** eksik aktarım alındı ve geçici parçalar boyut kaydı tutularak kaldırıldı. Son disk boşluğu **147,61 GiB**. Büyük model ağırlığı veya GPU eğitimi kullanılmadı. [Aktarım hata kaydı](../../artifacts/evaluations/iowa-long-history/attempted-2024-transports.json)

Iowa sonucu ABD’nin tek bir lisanslı toptan kanalı ve 2018 dönemi için dış veri kanıtı. Eyalet içi ilçe kodu ve USD, mevcut ülke ve GBP üretim arayüzlerinden farklı araştırma alanları. Yerel yayın revizyonu **`480b026`**. Projenin WAPE ölçümü ve D01 aday kabul sırası kullanıldı. Iowa’ya tam geçiş için kullanıcı ve danışmanın para birimi, bölge tanımı, hedef tarih ve kapsama onayı gerekir. Canlı model seçimi, veritabanı ve teslim belgelerine Iowa aktarımı yapılmadı. GitHub’a push yapılmadı. Yeni tarihte genelleme sınaması için aktarımı doğrulanmış bir dönem ve yeni bir bağımsız test planı gerekir. [D01](../decisions/D01-evaluation-policy.md) · [Akademik izlenebilirlik](rad-sdd-izlenebilirlik.md)

### Tekrar üretim komutları

2013–2017 geliştirmesi boş bir araştırma klasöründe şu komutlarla derlenir. 2018’in bu proje için bağımsız test hakkı tüketildi. Test açma makbuzu ve mühürlü sonuç birlikte saklanır.

```powershell
$contract = 'docs/contracts/iowa-long-history-fallback-v1.json'
$dir = 'artifacts/evaluations/iowa-earlier-repeat'
$py = Join-Path (Split-Path (Split-Path (Split-Path (Get-Command pwsh).Source))) 'python/python.exe'
$env:PYTHONPATH = (Resolve-Path 'backend').Path + ';' + (Resolve-Path 'artifacts/evaluations/experiment-python').Path
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:OPENBLAS_NUM_THREADS = '1'
& ./scripts/fetch_iowa_history.ps1 -Directory $dir -Contract $contract
& $py scripts/iowa_history_source.py $dir --first-year 2013
& $py scripts/iowa_history_experiment.py develop $dir --contract $contract
```

Mühürlü tek koşunun indirme ve puanlama giriş noktaları `fetch_iowa_history.ps1 -Test` ve `iowa_history_experiment.py test`. Sözleşme veya delil hash’i uyumsuzsa test çalışmaz. 2019–2023 için orijinal mühürle eşleşen kod, diskte ayrı bir kopyada tutuluyor. [İndirme betiği](../../scripts/fetch_iowa_history.ps1) · [Asıl pencerenin mühürlü kaynak kopyası](../../artifacts/evaluations/iowa-long-history/frozen-code/scripts/iowa_history_experiment.py)
