# Üçüncü aşama akademik inceleme ve tahmin sonuçları

30 Kasım 2026 · Online Retail II ve ChileCompra

## Sonuç

Dört kapsamın 12 aylık tarihsel deneylerinde en düşük WAPE şirket **%11,16**, ülke **%18,69**, ürün **%70,07**, müşteri **%72,51**. Bu aşamadaki segment deneyleri ürün ve müşteri referanslarını geçemedi. Şirket için %10, ülke için %15, ürün ve müşteri için %25 eşiklerine ulaşılamadı. Online Retail II’de yeni, bağımsız bir test dönemi bulunmuyor.

Bu aşamada iki yeni ölçüm elde edildi. Gerçekleşen segment cirosu verilse bile, geçmişten öğrenilen paylarla bireysel ürün ve müşteri hatası yüksek kaldı. ChileCompra’nın dört tarihsel arşivinden alınan 11.607 satırda siparişin gönderilmesi, kabul edilmesi ve son kaydın oluşması farklı günlere düşebiliyor. Bu iki bulgu, segment toplamını iyileştirmekten önce bireysel sipariş zamanını ve sepet içeriğini belirleyen, kesim tarihinde erişilebilir sinyali aramayı destekliyor. [İlk aşama](four-scope-research-report.md) · [İkinci aşama](phase2-strategic-results.md)

## Akademik çalışmalar ve tekrar üretilebilirlik

### Hein ve Lwin, segmentasyon ve XGBoost

Yayınevi özeti UCI Online Retail II’yi, müşteri, ürün ve coğrafya segmentasyonunu, segment başına haftalık ve aylık ciro serilerini, gecikme ve hareketli özetleri, mevsim ve tatil girdilerini, segment başına XGBoost’u ve doğrudan XGBoost karşılaştırmasını doğruluyor. Bildirilen ortalama WAPE **%19,22**, karşılaştırma **%24,60**. Tahmin edilen seriler özette segment ciroları olarak tarif ediliyor. Bizim canonical GBP tanımı ve dondurulmuş 2.403 ürün ile 395 müşteri kohortu için doğrudan bir karşılık kurulamadı.

Eylül 2026 sayı dizininden doğru PDF bağlantısı bulundu. Web ve doğrudan HTTP erişimi 403 ile sonuçlandı. Tam metin ve çalıştırılabilir kod erişimi doğrulanamadığından WAPE formülünü, ortalamanın birimini, tam ufuk ve dilim tarihlerini, iç içe veri ayırmayı, segment ve ölçekleyicinin her eğitim kesiminde tekrar öğrenilip öğrenilmediğini ve sızıntıyı bağımsız doğrulayamadım. Kronolojik işlem ifadesi tek başına bu ayrıntıları belirlemiyor. Sayısal tekrar üretim bu nedenle açık. [Yayınevi özeti](https://ijrpr.com/view.php?id=48322) · [Sayı dizini](https://ijrpr.com/archive.php?issue=9&volume=7) · [Yayınevinin PDF bağlantısı](https://ijrpr.com/uploads/V7ISSUE9/IJRPR70209.pdf)

### Murray, Agard ve Barajas, Air Liquide

Yazarın erişilebilir doktora tezinin 6. bölümünden deney protokolü doğrulandı. Air Liquide’ın yaklaşık beş yıllık teslimat geçmişi, uzun sözleşmeleri ve tank sensörüyle tetiklenen ikmal süreci var. Tezin özetinde bir milyondan fazla teslimat olayı, temizleme sonrasında yaklaşık 3.000 müşteri bildiriliyor. İşlem kaydı, teslimat tarihi ve miktarı, alıcı ve dağıtım konumunu içeriyor. Ölçülen hedef, teslimattan türetilen tüketim miktarı.

Müşteri serileri ölçekleniyor. Eğitim serilerinde Dynamic Time Warping uzaklığı hesaplanıp Ward bağlantılı hiyerarşik kümeleme ile on grup kuruluyor. Normalize üyelerin ortalama profiline grup başına `auto.arima` uygulanıyor. Her müşteri aynı grup şeklini alıyor, kendi ölçeği ve konumu geri yükleniyor. Z-ölçeklemenin ters dönüşümü yaklaşık olarak `ŷᵢₜ = μᵢ + σᵢ ẑg,ₜ`. Kişiye özel dönüşüm katsayıları ile sabit ciro payını çarpmak farklı işlemlerdir. Bu aşamada iki yaklaşım da kendi hedefimize uyarlanarak ayrı adaylar halinde sınandı.

Yaklaşık ilk dört yıl eğitim ve son yıl test. Tez, son yılda teslimatı olmayan müşterileri baştan dışlıyor. Bu seçim bizim ileriye bakmayan kohort kuralımıza uygun bir tekrar üretim zemini sağlamıyor. Ayrıca §6.4.6 temel yöntemleri ham haftalık teslimatla, öneriyi yumuşatılmış haftalık seriyle karşılaştırıyor. Tablo 6-1 MAPE, RMSE ve DTW veriyor. Tabloda önerinin RMSE’si daha düşük görünürken bitişik metin ters yönü bildiriyor. Farklı hedefler ve bu iç tutarsızlık yüzünden çalışmanın iyileşme oranını bizim WAPE’mize taşımadım. Orijinal teslimat kayıtlarının açık dağıtımı doğrulanamadı. [Yayınevi](https://doi.org/10.1016/j.cie.2018.02.007) · [Yazarın tezi, s. 89–102](https://publications.polymtl.ca/3174/1/2018_PaulMurray.pdf)

### Divakar, Ratchford ve Shankar, CHAN4CAST

Tam metindeki sistem merkezi veri ambarında perakende tarama, toptan sevkiyat ve büyük zincir verisini birleştiriyor. Yıllık ufukta kanal, bölge, ambalaj boyutu, kategori ve büyük perakendeci hesapları için satış hacmi üretiyor. Tablolar bölge bazında ve bölgeler birlikteyken doğrusal, log-doğrusal ve rastgele katsayılı modelleri kıyaslıyor. Denklem 2, fiyat ve promosyon özelliklerini belirli bir sırayla tahmin edip satış regresyonuna sokuyor. Önceden bilinen fiyat artışı, hava tahmini, tatiller, iş günü, yeni ürün ve toptan dönüşüm ayrı girdiler.

Dört haftalık market kanalı tutma örneğinde MAPE **%1,84**. Model fiyat ve promosyonu ayrıca tahmin ettiğinde dört haftalık MAPE **%2,83**, bölge–hafta MAPE **%8,35**. Bu koşulların raporda ayrı verilmesi, açıklayıcı değişkenlerin elde edilme zamanının etkisini gösteriyor. Anonimleştirilmiş şirket verisi, adet hacmi ve zincir hesapları bireysel Online Retail II GBP hedefine aktarılabilir sayı sağlamıyor. Uyarlanabilir ilkeler, planlanan fiyat ve promosyonun tarihli sürümünü tutmak ve bilinmeyen girdilerin tahmin hatasını son dereceye yansıtmaktır. [Tam metin, Tablo 4 ve §4.2.2](https://pubsonline.informs.org/doi/pdf/10.1287/mksc.1050.0135)

### Silveira Netto, Brei ve Hyndman, tahmin yapısı

São Paulo’da elektrik bileşeni üreticisine ait 13.719 B2B sipariş, Temmuz 2010–Eylül 2017. Seriler aylık ürün türü, kanal ve coğrafya düzeyinde kuruluyor. Bireysel alıcı bilgisi kapsam dışı. Model kıyasında kısa eğitim pencereleri de kullanılıyor. Birleştirilmiş yapıda 75 ay eğitim ve aynı 12 ay test kullanılıyor. ARIMA taban tahminleri, ürün, bölge ve kanal kriterlerini birleştiren yapılarda bottom-up, top-down ve uzlaştırma seçeneklerine giriyor. Bottom-up tüm kriterlerle düğümlerin %67’sinde en iyi MASE’yi veriyor, bazı seviyelerde başka yöntemler üstün. Orijinal ham veri gizli. Makale ilk aşama için dönüştürülmüş veri ve R kodu eki, ikinci aşama CSV’si için yazardan erişim bildiriyor. Ek indirme erişimi 403 döndürdü. Bu yüzden makalenin tasarımı incelendi, ampirik sonuç yeniden çalıştırılamadı. [Yazarın tam metni](https://robjhyndman.com/papers/hf_marketing.pdf) · [Yayınevi ve veri erişim beyanı](https://doi.org/10.1002/asmb.2823)

### Retail Intelligence Platform ve sipariş davranışı

Açık projenin README’si aynı Online Retail II ham kaynağını, **22.523** yayımlanmış tekrar satırını, iade ve işlem ücreti ayrımını ve iptal edilen iki aşırı toplu siparişi belgeliyor. Çakışan sayı ikinci aşamanın ham denetimiyle örtüşüyor. Kaynak SQL, 1–9 Aralık 2010’da ikinci çalışma sayfasındaki kopyayı tutuyor. Kodda ortak HistGradientBoostingRegressor, gecikmeli adet ve fatura sayısı, kayan medyan, sıfır oranı ve mağaza düzeyi özellikleri var. Bir ve üç haftalık eğitim etiketlerinin kesimden önce tamamlanmasına ayrı sınır konuyor. Buna karşılık en az 80 aktif hafta filtresi test haftalarını da içeren tam tabloda, kayan değerlendirmeden önce uygulanıyor. Bu yüzden ürün seçimi bizim ileriye bakmayan kohort kuralımızı karşılamıyor. Satışın %55’ini oluşturan 791 üründe 26 haftalık kayan **adet** testinin bildirilen WAPE’si bir hafta **%64,1**, üç hafta **%47,1**. Dört hafta ortalaması **%66,2 / %52,2**. Müşteri skoru 90 gün içinde yeniden sipariş sınıflandırması. Gradient boosting AUC **0,797**. Aynı sepette bir ürün gizlenerek ölçülen öneri isabeti, gelecek sepeti öngördüğümüzü göstermez. Tam tahmin deneyleri bu aşamada yeniden çalıştırılmadı. [Proje ve sonuçlar](https://github.com/S-Harshni/Retail-Intelligence-Platform#results) · [Veri temizleme](https://github.com/S-Harshni/Retail-Intelligence-Platform/blob/main/sql/01_staging.sql) · [Tahmin kodu](https://github.com/S-Harshni/Retail-Intelligence-Platform/blob/main/src/retail/forecasting.py)

Fader, Hardie ve Shang’ın BG/BB modeli, dönemsel satın alma olasılığı ile müşterinin etkin kalmasını iki süreç olarak ifade ediyor. Diğer BG/NBD çalışması tekrar işlem sayısını tahmin ediyor. Bu çalışmalardan çıkarılabilecek test, zamanlı gelir etiketinde önce işlem sıklığı sinyalini, sonra koşullu sepet büyüklüğü ve ürün dağılımını doğrulamak. Aynı müşterinin siparişi ile ürün satışı bir fatura olayının iki görünümü. Aynı faturayı kopuk iki bağımsız örnek olarak görmek tedarik yükünü hatalı dağıtabilir. Model ancak fatura olayından önce erişilebilen dayanak sağlamışsa değerlendirilebilir. [BG/BB tam metni](https://www.brucehardie.com/papers/020/fader_et_al_mksc_10.pdf) · [BG/NBD tam metni](https://www.brucehardie.com/papers/018/fader_et_al_mksc_05.pdf)

## Online Retail II pilotu

İlk başlangıç **30 Kasım 2010** ve hedef **Aralık 2010–Kasım 2011**. İkinci başlangıç **31 Mayıs 2011** ve hedef **Haziran–Kasım 2011**. 2.403 ürün ve 395 müşteri Kasım 2010 kohortunda kaldı. Brüt pozitif GBP verisi canonical v1 hash’i ile doğrulandı. Aylık fatura cirosu her üye ve ayda canonical gelire eşleşti. Aralık 2010 ham kaynak örtüşmesi duyarlılığı önceki raporda yer alıyor. Bu pilot aynı v1 hedefini kullandı.

Önceki deneylerde bireysel hurdle, günlük olay aralığı, faktör, eşi olan ürün/müşteri ağları ve miktar–fiyat bağımlılığı sınanmıştı. Bu pilotta gruptaki satış düzeyi ve **satışın grup içindeki paylaşımı** bağımsız olarak değiştirildi. Önceki sipariş pilotunun gerçekleşen adet ve fiyat ayrıştırmasını yeniden çalıştırmaya gerek kalmadı.

- Her kesimde son 12 aydan ciro yüzde 50 ve 90 dilimleri, toplam fatura sayısı medyanı ve pozitif aylarda fatura başına adedin göreli oynaklığı medyanıyla gruplar kuruldu. Üründe 11, müşteride 10 dolu grup oluştu. En küçük ürün grubundaki tek üye dahil bütün seriler skorlandı.
- Grup tahmini geçen yılın aynı ayının %65’i ile son altı ay medyanının %35’i. Sabit pay her üyenin son 12 ay gelir oranı. Dinamik pay, dört ay yarı ömürlü gelir oranı ile aynı takvim ayının payını birleştiriyor. Sezon payının ağırlığı ilk adımda %25 ve ufukla azalıyor.
- Portföy varyantı dinamik sonucu yalnızca ilgili dondurulmuş kohortun toplamına uzlaştırıyor. Şirketin bütün cirosu ayrıca ölçülen kapsam. Karışım, dinamik tahmin %30 ve doğrudan etkinlik referansı %70. Ortak profil varyantı her seriyi kendi ortalama ve standart sapmasıyla ölçekleyip grup ortalamasını tahmin ediyor ve her üyede ölçeği geri yüklüyor.
- Tanıda, tahmin edilen dinamik paya gerçekleşen grup toplamı veya tahmin edilen grup toplamına gerçekleşen üye payı verildi. İki değişim yalnızca hata kaynağını sınamak için ölçüm tarafında yapıldı.

### 12 ay ve ikinci başlangıç

| Kasım 2010 başlangıcı, 12 ay | Ürün WAPE % | Müşteri WAPE % |
| --- | ---: | ---: |
| Önceki en iyi tarihsel aday | 70,07 | 72,51 |
| Bu deneyin doğrudan etkinlik karşılaştırması | 73,69 | 75,57 |
| Sabit pay | 90,45 | 84,83 |
| Dinamik pay | 86,97 | 83,56 |
| Kohort toplamına uzlaştırılmış dinamik pay | 86,86 | 82,74 |
| Ortak normalize profil ve kişisel ölçeğe dönüş | 89,45 | 84,59 |
| %30 dinamik pay karışımı | 76,72 | 77,12 |
| Grup düzeyinde tahmin, segment-ay | 42,90 | 32,46 |
| Doğrudan tahminler gruba toplandığında, segment-ay | 27,42 | 28,95 |
| Tanı, gerçekleşen grup toplamı | 67,48 | 72,69 |
| Tanı, gerçekleşen bireysel paylar | 42,90 | 32,46 |

Geçmiş paylar yerine gerçek payları vermek, dinamik tahmini üründe **44,07**, müşteride **51,10 yüzde puanı** düşürdü. Tam grup toplamını vermek sırasıyla **19,49** ve **10,87 puan** düşürdü. Farklar test edilen dağıtım kuralına koşullu. Grup toplamının çok daha kararlı olması, bireysel hata hedefini tek başına çözmedi. Daha iyi sonuç için özellikle kimin alışveriş yapacağı ve nasıl bir sepet oluşturacağı hakkında zamanlı bilgi gerekir.

Mayıs 2011 başlangıcında 6 aylık doğrudan referans ürün **%60,57**, müşteri **%66,69**. %30 karışım **%61,88 / %67,81**, ortak normalize profil **%71,07 / %73,43**. Müşteri segmentlerinin grup WAPE’si **%20,00** düzeyindeyken dinamik bireysel tahmin **%72,39**. Bu fark düşük segment skorunun aynı veri üzerinde bile bireysel başarıyı temsil etmediğini gösteriyor.

İlk tarihsel adımda %30 karışım doğrudan referansı üründe **%62,89 → %62,33**, müşteride **%76,20 → %75,34** iyileştirdi. Mayıs başlangıcında ilk adım **%63,28 → %66,39** ve **%62,77 → %64,31** ile kötüleşti. Yeni ay başı yöntemi için tekrarlanabilir kazanım oluşmadı. Bu değerler, ayrı kayan ay başı değerlendirmesinin ortalamasından farklı deneylere aittir.

### Dört kapsamın metrikleri

Kasım 2010 sonu sabit başlangıç. WAPE sütunları aylık seri-ay hata havuzudur. Şirket ve ülke referansı önceki hafta günü adayından, ürün ve müşteri pilotu %30 dinamik karışımdan geliyor. MAPE sıfır gerçekleşme bulunan kapsamlarda tanımsız.

| Kapsam | Tarihsel en düşük 12 ay WAPE % | Karşılaştırılan 12 ay WAPE % | MAE GBP | RMSE GBP | Bias % | MAPE % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Şirket | 11,16 | 11,16 | 97.381,99 | 148.313,12 | −5,75 | 10,98 |
| Ülke | 18,69 | 18,69 | 7.649,88 | 30.649,24 | −5,07 | Tanımsız |
| Ürün | 70,07 | 76,72 | 139,55 | 548,29 | +21,40 | Tanımsız |
| Müşteri | 72,51 | 77,12 | 531,96 | 1.697,68 | +4,88 | Tanımsız |

Müşteri karışımı önceki düşük WAPE adayından daha düşük RMSE ve daha az mutlak bias verdi. MAE yükseldi. Ürün karışımında MAE, RMSE ve bias önceki adayın üzerinde. İki aday da D01’e göre tarihsel hata kazanımını karşılamıyor. Tahmin amacı ve kabul kuralı için [D01](../decisions/D01-evaluation-policy.md) ve [RAD/SDD izlenebilirliği](rad-sdd-izlenebilirlik.md).

Her hücre sırayla **ay adımı / ilk h ayın birleşik aylık WAPE’si / her seride h ay önce toplanıp hesaplanan kümülatif ciro WAPE’si**. 12. satırın son sayısı yıllık toplamların hatasıdır. Bu sayıdan aylık performans eşiği çıkarılamaz.

| Ay | Şirket % | Ülke % | Ürün % | Müşteri % |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 35,06 / 35,06 / 35,06 | 37,27 / 37,27 / 37,27 | 62,33 / 62,33 / 62,33 | 75,34 / 75,34 / 75,34 |
| 2 | 5,03 / 24,44 / 24,44 | 21,57 / 31,68 / 30,93 | 81,97 / 69,17 / 57,45 | 92,92 / 80,78 / 57,23 |
| 3 | 5,67 / 20,47 / 18,07 | 18,61 / 28,92 / 25,10 | 86,49 / 72,90 / 55,92 | 84,14 / 81,54 / 48,94 |
| 4 | 16,75 / 19,64 / 10,25 | 27,23 / 28,54 / 16,30 | 76,80 / 73,78 / 54,10 | 69,71 / 79,12 / 46,42 |
| 5 | 21,56 / 19,91 / 5,67 | 27,18 / 28,34 / 12,39 | 96,22 / 77,10 / 55,16 | 138,34 / 85,89 / 48,10 |
| 6 | 11,17 / 18,42 / 6,61 | 16,17 / 26,24 / 12,16 | 72,18 / 76,33 / 53,25 | 59,90 / 81,26 / 44,46 |
| 7 | 0,86 / 15,88 / 5,78 | 11,36 / 24,09 / 10,21 | 87,02 / 77,63 / 53,47 | 73,18 / 80,07 / 39,45 |
| 8 | 11,41 / 15,34 / 6,45 | 13,84 / 22,86 / 10,02 | 78,22 / 77,70 / 53,03 | 77,66 / 79,78 / 38,88 |
| 9 | 6,98 / 14,40 / 6,51 | 11,13 / 21,54 / 9,86 | 85,09 / 78,42 / 53,46 | 91,37 / 81,11 / 37,75 |
| 10 | 12,98 / 14,21 / 7,39 | 18,32 / 21,10 / 10,32 | 74,05 / 77,94 / 52,70 | 64,16 / 78,91 / 34,33 |
| 11 | 1,51 / 12,57 / 6,24 | 16,93 / 20,57 / 9,14 | 76,22 / 77,77 / 52,76 | 78,86 / 78,90 / 35,32 |
| 12 | 2,84 / 11,16 / 5,75 | 7,57 / 18,69 / 8,29 | 69,30 / 76,72 / 52,35 | 63,33 / 77,12 / 34,01 |

## ChileCompra ve alternatif veri

Mart–Mayıs 2019 ile Mart 2020 arşivlerinin ilk **512 KiB**’lik sıkıştırılmış bölümleri, HTTP 206 doğrulamasıyla okundu. Tam arşivlerin toplamı **419.384.981 bayt**. Anonim sonuçta ham satır ya da kurum adı tutulmadı. 11.607 okunabilir sipariş satırında toplam 4.412 satır **Recepción Conforme** durumundaydı. 11.147 satırda geçerli kabul tarihi var ve bunların 7.184’ünde kabul gönderimden sonraki bir günde. 1.137 satırın son değişiklik günü gönderimden sonra. 8 satırda sipariş ve satır para birimi farklı, 352 satırda miktar × net fiyat ile bildirilen net satır tutarı 0,01 birimden fazla ayrışıyor. Bu farklar inceleme gerektirir. İskonto, masraf, yuvarlama ve döviz etkisi anlaşılmadan satırlar hatalı ilan edilemez.

Dört arşiv bölümünde ortak görülen **55 tedarikçi**, **88 kamu alıcısı**, **127 UNSPSC sınıfı** ve **29 tedarikçi–alıcı–UNSPSC bileşimi** var. Örnek ayın ilk bölümü olduğu için bu sayılar bir tedarikçinin kapsamasını veya devamlılık oranını ölçmüyor. En az üç pozitif satırlı bileşimlerde sipariş satırı miktarının değişim katsayısı medyanı aylara göre **0,42–0,57**. Bir satır farklı birim veya farklı teknik tanımdaki ürünleri içerebilir. Bu istatistiği aylık SKU oynaklığı olarak kullanmadım.

Resmî sözlük ve direktif, sipariş kabulü, teslimin uygun bulunması, fatura ve ödemenin farklı olaylar olduğunu gösteriyor. Örneklerde gönderim, kabul ve son değişiklik alanı var. Ayrı teslim kabul zamanı ve fatura satırı bağlantısı ortaya çıkmadı. Alıcı bölgesi Şili içi idari bölge, ürün kodu UNSPSC sınıfı. Bu kaynak kamu platformundaki sipariş hacmi için geliştirme adayı olabilir. Bir tedarikçinin bütün satışını, ülke kapsamını ve tekil SKU cirosunu doğrulamak için ilave belge gerekir. Arşivin 2007’den başlayan takvimi 48 aylık bir pencere için yeterli tarih aralığı verir. Kimlik ve kayıt sürekliliği ile bağımsız son 12 ayın uygunluğu henüz kanıtlanmadı. Bu nedenle model skoru veya yeni bağımsız test üretmedim. [Resmî arşiv kılavuzu](https://transparenciachc.blob.core.windows.net/oc-da/Instructivo_descargar_historico_OC_LIC.pdf) · [Sipariş sözlüğü](https://www.chilecompra.cl/wp-content/uploads/2026/03/Documentacion-API-Mercado-Publico-oc.pdf) · [Ödeme ve teslim kabul direktifi](https://www.chilecompra.cl/wp-content/uploads/2026/02/72-B-directiva-pago-oportuno.pdf)

- **Würth.** Açık kurum vaka çalışması SAP ve malzeme akış verisinden paket hacmi tahminini belgeliyor. Açık fatura/SKU–müşteri paneli veya protokole uygun performans skoru bulunamadı. Air Liquide tezi uzun satın alma sözleşmesi ve tank ikmali gibi düzenlilik kaynaklarını açıklıyor. Ham dosya için açık arşiv doğrulanamadı. [Würth vaka çalışması](https://www.peakboard.com/success-stories/wuerth) · [Air Liquide araştırması](https://publications.polymtl.ca/3174/)
- **Perakende sadakati.** dunnhumby The Complete Journey iki yılda 2.500 sık alışveriş yapan haneyi kapsıyor. Kampanya ve hane bağlantısı iyi bir geliştirme sinyali. İki yıllık süre, seçili panel ve tek perakendeci 48 aylık dört kapsam koşulunu karşılamıyor. Önceki ALSPAC arşivi daha uzun. Araştırma erişimi güvenli ortam ve onaya bağlı. [dunnhumby kaynak açıklaması](https://www.dunnhumby.com/source-files/) · [ALSPAC veri notu](https://pmc.ncbi.nlm.nih.gov/articles/PMC13760144/)
- **Elektronik fatura.** Şili Mikroveri çalışması fatura satırı açısından daha yakın. Mikroveri başvuru yoluna veya kurumsal arşive geçmek erişim, veri sahibi ve çalışma koşulları açısından ayrı karar gerektiriyor. [Şili Merkez Bankası erişim açıklaması](https://www.bcentral.cl/documents/33528/3544110/Presentaci%C3%B3n_Acceso_Microdatos.pdf/117db19c-4f41-1d42-33ba-64a8889ee3ed)

## Önceden eğitilmiş modeller

- **Chronos-2.** Apache-2.0, 120 milyon parametre, CPU ve GPU, çok serili ve kovaryatlı kullanım, 1.024 adım desteği. Gerçek ve sentetik eğitim karışımı var. UCI hedeflerinin ön eğitimde bulunmadığı doğrulanamadı. **Chronos-2-Synth** yalnız sentetik ön eğitim beyanı ve 476 MB ağırlığı ile doğrudan tarihsel dizi örtüşmesi bakımından daha temiz aday. Yine de mevcut UCI penceresi tekrar kullanılmış araştırma dönemi olur. [Chronos-2 kartı](https://huggingface.co/amazon/chronos-2) · [Sentetik kart](https://huggingface.co/autogluon/chronos-2-synth) · [Ağırlık boyutu](https://huggingface.co/autogluon/chronos-2-synth/blob/main/model.safetensors)
- **TimesFM 2.5.** Apache-2.0, 200 milyon FP32 parametre, kabaca 800 MB ham ağırlık. Resmî örnekte 12 adım var. Eğitimde GIFT-Eval, Wikimedia ve Trends, sentetik ve artırılmış veriler kullanılıyor. Wikimedia kesimi Kasım 2023, Trends 2022 sonu. Bunlar Online Retail II için dışlama kanıtı sağlamıyor. [Google model kartı](https://huggingface.co/google/timesfm-2.5-200m-pytorch)
- **Moirai-2.0-R-small.** CC BY-NC 4.0 ağırlıklar. GIFT-Eval/Chronos alt kümeleri, sentetik veri ve yayımlanmayan operasyon serileri. Otoregresif çok adım mümkün. UCI için örtüşme ve kullanım koşulları ek doğrulama gerektiriyor. [Salesforce model kartı](https://huggingface.co/Salesforce/moirai-2.0-R-small) · [Uygulama](https://github.com/SalesforceAIResearch/uni2ts)

Üç kartta da dondurulmuş kohortta sıfır satışlı dönemleri ve 12 aylık bireysel GBP WAPE’yi kapsayan karşılaştırılabilir sonuç bulunmadı. Yerel makine 31,6 GiB RAM ve 8 GiB VRAM ile küçük bir CPU/GPU pilotuna aday. Mevcut araştırma Python’ında Torch ve Chronos kurulu değil. Fonksiyonel test ve bağımsız gelişim dönemine erişim olmadan 476 MB ağırlık ve ek çalışma ortamı kurulumuna kaynak ayrılmadı. Bağımsız bir geliştirme paneli olduğunda tek model, sabit 12 aylık ufuk ve aynı kohortla sınanabilir.

## Doğrulama ve tekrar üretim

İki tarih kesiminde kesim sonrası girdileri değiştirerek tahmin çıktılarının birebir aynı kaldığı kontrol edildi. Sabit ve dinamik paylar grup toplamına, uzlaştırılmış ciro da kohort toplamına eşleşti. Canonical aylık satır eşitliği bütün 2.798 ürün/müşteri için doğrulandı. Yeni geliştirme ve bağımsız 12 aylık test için ayrı zaman aralığı yok. Dominick’s ve BPS’nin ayrılmış test kayıtları bu aşamada tekrar açılmadı.

Araştırma iki yerel Python betiği ve iki JSON sonuç dosyası üretti. D01 ve SDD’nin MAE, RMSE ve bağımsız test koşulları karşılanmadı. Çalışan yerel yayın `480b026` üzerinden devam ediyor. Ana veri sözleşmesi veya teslim PDF’si değişikliği kullanıcı ve danışman onayına bağlı. Güncel Compose doğrulaması açık.

Son segment koşusu, canonical dosyayı okuma ve bütün metrikler dahil **36,93 saniye**, tek CPU iş parçacığıyla çalıştı. İlk pay pilotu **35,79 saniye** sürdü. Son ChileCompra profili **7,72 saniye**, arşivlerden **2 MiB** aldı. Tüm şema denemeleri ve son doğrulama dahil arşivlerden yaklaşık **4,53 MiB** okundu. İki nihai JSON toplam **551.113 bayt**. Air Liquide tezi için geçici **4.097.303 bayt** indirildi. Model ağırlığı indirilmedi ve GPU eğitimi yapılmadı.

İzleyen bağımsız deney için en güçlü aday, gönderim, teslim, fatura ve kayıt zamanı birbirinden ayrılmış, aynı satırda SKU ve alıcı kimliği olan uzun işlem arşivi. Böyle bir arşivde siparişin adet ve vade bilgisi, ilk 6 ve 12 aylık tahminlerde aynı sabit kohortta ilave girdi olarak sınanabilir. Dört kapsamın aylık WAPE eşikleri araştırma hedefi olarak açık.

```powershell
$dir = 'artifacts/evaluations/goal-academic'
$env:PYTHONPATH = 'backend'
uv run --project backend --locked --extra forecasting python scripts/phase3_segment_allocation.py data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json "$dir/phase3-segment-allocation-repeat.json"
python scripts/phase3_chilecompra_sample.py "$dir/phase3-chilecompra-sample-repeat.json"
```

- [Segment deney kodu](../../scripts/phase3_segment_allocation.py) · [Tüm ufuklar ve tanılar](../../artifacts/evaluations/goal-academic/phase3-segment-allocation.json)
- [ChileCompra örnek kodu](../../scripts/phase3_chilecompra_sample.py) · [Anonim sütun, zaman ve tutar kanıtı](../../artifacts/evaluations/goal-academic/phase3-chilecompra-sample.json)
- [Şirket ve ülke önceki ufuk verileri](../../artifacts/evaluations/goal-academic/phase2-calendar-exposure.json) · [Ürün önceki aday](../../artifacts/evaluations/goal-academic/pooled-absolute-all-horizons.json) · [Müşteri önceki aday](../../artifacts/evaluations/goal-academic/weekly-factor-all-horizons.json)
