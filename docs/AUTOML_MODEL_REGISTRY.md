# Model envanteri ve veri uygunluğu

[Çalışan kayıt](../backend/app/automl.py) ile [tahmin fonksiyonları](../backend/app/automl_estimators.py) aynı backend paketindedir. GET /api/v1/automl her yöntem için kimlik, ad, sürüm, özellikler, kapsam, gereksinimler, maliyet, uygunluk ve ret gerekçesini döndürür. Aşağıdaki 20 yöntem CPU'da aylık GBP cirosu için çalışır. Modelin kendisi olasılık dağılımı üretmez. Ortak tarihsel hata bandı yeterli doğrulama geçmişine bağlıdır.

| Yöntem kimliği | Kural | İlk eğitim kesiti |
|---|---|---|
| naive | Son gözlem | 12 ay |
| seasonal_naive | Geçen yılın aynı ayı | 12 ay |
| median_12 | Son yılın medyanı | 12 ay |
| moving_average | Son üç ayın ortalaması | 12 ay |
| weighted_average | Son üç aya 1, 2, 3 ağırlıkları | 12 ay |
| half_seasonal_median | Mevsimsel naif ve medyanın ortalaması | 12 ay |
| drift | İlk ve son gözlem arasındaki aylık farkla uzatma | 12 ay |
| ses | Basit üstel düzeltme, varsayılan 0,3 | 12 ay |
| holt | Seviye ve eğim, 0,3 ve 0,1 | 12 ay |
| theta | Sabit katsayılı mevsimsiz Theta | 12 ay |
| sba | Croston oranına sapma düzeltmesi | 12 ay, en az %20 sıfır |
| tsb | Satış olasılığı ile satış büyüklüğünü ayrı günceller | 12 ay, en az %20 sıfır |
| hurdle | Pozitif ay oranı × pozitif medyan | 12 ay, en az %20 sıfır |
| calendar | Geçmiş günlük medyan hız × hedef ayın gün sayısı | 12 ay |
| adaptive_median | İç doğrulamada mevsimsel naif veya medyan | 24 ay |
| ensemble | İç doğrulama toplam mutlak hatasına göre ters ağırlıklı üçlü karışım | 24 ay |
| tuned_ses | 0,1 ile 0,9 arasında beş katsayı, iç doğrulama | 24 ay |
| extra_trees | Gecikmeler, ortalama, medyan ve satış sayısıyla 24 rastgele eşikli ağaç, derinlik 4 | 24 ay |
| quantity_price | Geçen yılın aylık adedi × son yılın satış yapılan aylarındaki medyan birim gelir | 12 ay, ürün ve adet |
| half_mean_3 | Yakın dönem üç aylık ortalamasının yarısı | 12 ay, ürün, en az %20 sıfır |

Hızlı mod ilk altı yöntemi dener. Otomatik mod ayarlı SES dışında uyumlu yöntemleri, kapsamlı mod tüm uyumlu yöntemleri çalıştırır. Korunan bir yöntem ek kıyas olarak havuza dönebilir. Manuel modda seçilen yöntem ve mevsimsel referans çalışır. Eğitim maliyeti iç arama ve ağaçlarda orta, diğerlerinde düşük kabul edilir. Ölçülen süreler ayrıca saklanır.

## ASTRA 01–42 karar özeti

[Deney sicili](EXPERIMENT_REGISTRY.md) aynı numaralı farklı veri kollarını ayırır. Aşağıdaki gruplar ortak bir sıralama oluşturmaz.

| Deneyler | Bulguların uygulamadaki karşılığı |
|---|---|
| 01–03 CER-DIST, CER-MIX, IA-REV, IA-TEST, IA-OOF, IA-FWD | Sıçrama ve karışım araştırması. Kapanmış iç pencerelerden ağırlık öğrenme ve RMSE koruması |
| 04–07 IA-CATALOG, REPEAT, TIMING, RISK | Kohort değiştiğinde aynı başarı çıkarılamaz. Seri seçimi ve hedef ay maskesi ortak |
| 08–11 GBP-MIX, GBP-BULK, DC-OPEN, IA-FAMILY | Farklı kaynakların fiyat ve sipariş bilgisini taşımak için kanıt yok. GBP klasik seçimi korunur |
| 12–17 IA-PACE, SHARE, CHECK, RECURRENCE, INTERVAL, LOCK | Yaşam döngüsü ve talep aralıkları profile taşındı. Iowa 2021 doğrulaması tüketildi |
| 18–22 IA-ANNUAL, VOLUME, OFFSET, ADOPTION, REACH | Hacim ve yaygınlık farklı hedefler. Mağaza verisi olmayan dosyada erişim hesabı yok |
| 23–27 IA-PULSE, DAYS, GROUP, QUANTITY, PHASE | Takvim ve adet × fiyat hipotezleri tek seri için yeniden tanımlandı |
| 28–30 IA-VARIANCE, GBP-BOUND, GBP-ANALOG | Oynaklık ve seyrek talep ayrı gösterilir. [Varyans raporu](ASTRA_VARIANCE_RESULTS.md) |
| 31–35 CER-PLAN, CYCLE, RIVAL, CHOICE, TIMING | Gerçekleşmiş kampanya ya da rakip fiyatını önceden biliyormuş gibi kullanmak yasak. [Plan](ASTRA_PLAN_RESULTS.md), [rakipler](ASTRA_RIVAL_RESULTS.md) |
| 36–39 CER-PHASE, ALERT, SIZE, COST | own ve koşullu sıçrama araştırmada kalır. [Sonuçlar](ASTRA_PHASE36_RESULTS.md) |
| 40–42 CER-STORE, TRAFFIC, FOOTPRINT | Mağaza paneli ve kampanya geçmişi gerekiyor. [Sonuçlar](ASTRA_STORE40_RESULTS.md) |

[UK MMO](ASTRA_MMO_RESULTS.md) ayrı deney koludur. 2024 doğrulamasında %20,21 WAPE tek başına yeterli görülmedi. [Iowa](ASTRA_CATALOG_RESULTS.md) geliştirmesinde %30 altı örnekler, farklı kohortlarda genelleme kanıtı oluşturmaz.

## Neden daha fazla yöntem yok?

Kanonik şema mağaza, kampanya, trafik ve önceden arşivlenmiş fiyat planı taşımaz. Dominick’s own, kampanya ağırlıkları ve mağaza kapsamı kaynak kısıtlıdır. Hurdle, takvim, adet ayrıştırma ve yakın dönem kuralları bu çalışmalardan esinlenen yerel adaylardır. Orijinal USD modellerinin başarısı bu adaylara atfedilemez.

Holt-Winters, geniş ETS ve AutoARIMA araması için kısa geçmişte çok az mevsim var. XGBoost, LightGBM, CatBoost, Random Forest, Tweedie, ortak kantil, global öğrenme, stacking ve uzman karışımları için varlıklar arası ortak eğitim, maliyet ve iç doğrulama protokolü gerekir. Mevcut XGBoost araştırma hattı korunur. Chronos, TimesFM, N-BEATS, N-HiTS, TiDE ve TFT için ön eğitim örtüşmesi, ağırlık dağıtımı veya daha uzun panel eğitimi ayrıca değerlendirilmelidir. Bu sürüm bu aileler için yeni sayısal başarı iddiasında bulunmaz.
