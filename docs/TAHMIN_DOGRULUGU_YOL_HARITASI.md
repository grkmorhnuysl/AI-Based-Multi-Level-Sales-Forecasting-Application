# Tahmin Doğruluğunu Artırma ve İkinci Sürüm Yol Haritası

Tarih: **17 Kasım 2026** · Sürüm: **2.0** · Durum: **Aktif takip planı**

Bu belge, `GELISTIRME_YOL_HARITASI.md` ile kurulan uygulamanın sonraki geliştirme planıdır. Eski F00–F13 kayıtları tarihsel kanıt olarak korunur. Bundan sonraki işler **D00–D09** üzerinden takip edilir. Bu dosya tek güncel takip kaynağıdır; kök dizindeki aynı adlı dosya buraya yönlendirir.

**Ana hedef:** Aynı veri, seri ve tahmin ufkunda mevcut yönteme göre daha düşük hata, kabul edilebilir toplam sapma ve tekrarlanabilir değerlendirme sağlayan modelleri uygulamaya almak. Belirli bir doğruluk oranı garanti edilmiyor; aşağıdaki hedefler gerçekleşmiş başarı değil, önceden tanımlanacak kabul koşullarıdır.

## 1. Nereden başlıyoruz?

17 Kasım incelemesi kaynak kodu ve kayıtlı kanıtların okunmasına dayanır. Bu plan hazırlanırken modeller yeniden eğitilmedi, test paketi veya canlı servisler yeniden çalıştırılmadı.

| Mevcut durum | Kanıt ve sonucu |
|---|---|
| CSV → PostgreSQL → worker → saklanan tahmin → React akışı ve dört kapsam mevcut | [Geliştirme kaydı](STATUS.md), [F11](evidence/F11.md), [F12](evidence/F12.md). Altyapıyı baştan kurmak gerekmiyor. |
| Online Retail II'de 24 tam ay var; Aralık 2011 kısmi | [Deney v1](contracts/experiment-v1.json). Altı aylık test mevcut; üretilen 12 aylık demo, doğrulanmış 12 aylık başarı anlamına gelmiyor. |
| İlk pooled XGBoost deneyi seasonal naive'ı geçemedi | [F09](evidence/F09.md): validation MAE ülke/ürün/müşteri için sırasıyla %80,61 / %11,39 / %4,36 daha yüksek. Daha karmaşık model otomatik olarak daha iyi değil. |
| Medyan ürün ve müşteride umut veriyor | [Terfi karşılaştırması](evidence/forecast-promotion.md): tarihsel testte ürün MAE %33,08, müşteri MAE %22,21 azaldı. Ürün WAPE %61,56; müşteri WAPE %69,06 ve müşteri toplam sapması −%23,33. |
| Medyan zaten deneysel olarak uygulamaya bağlı | `forecast_jobs.py`, `median_model.py`: `median_12` yalnız eşleşen Online Retail II verisinde ürün/müşteri için isteğe bağlı. Bu entegrasyonu yeniden yapılacak iş saymıyoruz. |
| Günlük sinyallerle kısa ufuk denendi | [Günlük sinyal deneyi](evidence/recency-revenue.md): seçilen ürün adayında WAPE %51,65 fakat sapma −%32,43. Hata azalırken eksik tahmin riski büyüyebiliyor. |
| M5 üzerinde 12 aylık ürün adedi deneyi var | [M5](evidence/m5-annual-quantity.md): karma yöntem MAE'yi CA_1'de %11,44, on mağaza toplamında %7,81 azalttı. Bu sonuç ciro, müşteri veya yeni bir bağımsız test başarısı olarak taşınamaz. |
| Teslimde bazı insan doğrulamaları açık | Ekip üyesiyle temiz kurulum, süreli demo, resmi tarih/RAD teyidi ve kuruma teslim [STATUS](STATUS.md) içinde açık. Yeni plan bunları tamamlanmış saymaz. |

**Çıkarım:** Başlıca darboğazlar bağımsız ve yeterince uzun veri, seyrek satışlar, çok adımlı tahmin ve düşük tahmin sapmasıdır. İlk yatırım büyük bir hiperparametre taraması olmamalı. Mevcut medyan, karma model ve günlük sinyal deneylerini ortak değerlendirmeye taşımak daha anlamlıdır.

## 2. Başarıyı nasıl ölçeceğiz?

### 2.1 Birbirinden ayrı üç değerlendirme

1. **Yıllık planlama:** Tek başlangıçtan 12 ay üretilir; ara aylarda gerçekleşenler modele verilmez. Ana ürün hedefi budur.
2. **Aylık operasyon:** Her ay yalnız o ana kadar gelen gerçek veriyle bir ay ileri tahmin edilir. Ayrı deney ve sonuç tablosu kullanılır.
3. **Toplam planlama:** Şirket/ülke veya uygun seri kohortunun toplamı değerlendirilir. Toplamda iyi sonuç, tekil ürün/müşteride iyi sonuç diye sunulmaz.

GBP ciro ile adet hedefleri ayrı tutulur. M5 için `mae_units` gibi doğru birim alanları kullanılır; mevcut ciro kodundaki `mae_gbp` alanına adet yazılmaz.

### 2.2 Ortak metrik sözleşmesi

`y` gerçekleşen, `ŷ` tahmin olsun. Her raporda kapsam, hedef, birim, dönem, origin, ufuk, seri/gözlem sayısı ve kohort kimliği bulunur.

| Metrik | Kullanımı ve sınırı |
|---|---|
| MAE | `mean(abs(ŷ-y))`. Ana seçim metriği; aynı entity-ay kümesinde karşılaştırılır. |
| RMSE | Büyük hataların kontrolü; MAE düşerken ağır hataların büyümesini yakalar. |
| WAPE | `100 × sum(abs(ŷ-y)) / sum(y)`. Hacim ağırlıklı hata; %100'ü aşabilir. Toplam actual sıfırsa `null` ve gerekçe. |
| Bias | `100 × sum(ŷ-y) / sum(y)`. Pozitif fazla, negatif eksik tahmin. Toplam actual sıfırsa `null`. |
| Seri ve segment sonuçları | Seri başına MAE, WAPE tanımlılık oranı, iyileşen/kötüleşen seri sayısı; yüksek hacimli serilerin küçükleri örtmesini engeller. |
| Ufuk ve yıllık toplam hatası | h=1…12 MAE/WAPE; ayrıca seri bazında 12 aylık toplamların mutlak hatası. Aylık hatalar toplamda birbirini silebilir. |
| Kapsama | Tahmin verilen seri sayısı ve ciro payı; dışlanan/yeni seriler ile eksik kimlik grupları ayrıca gösterilir. |

MAPE'den `100 − MAPE` veya WAPE'den `100 − WAPE` adıyla doğruluk yüzdesi üretilmez. MASE/RMSSE daha sonra eklenebilir; eğitimde ölçek paydası sıfırsa veya mevsimsel ölçek için yeterli geçmiş yoksa tanımsızlık korunur. Ölçekleme paydaları yalnız eğitimden hesaplanır.

### 2.3 Modelin varsayılan yönteme geçiş kapısı

Bu politika **D01'de test açılmadan kilitlenecek öneridir**:

- Aynı seri-ay çiftlerinde yürürlükteki modele göre en az **%5 göreli MAE azalması** ve **RMSE'de kötüleşmeme**. Seasonal naive ayrıca her koşuda referans olarak kalır. Referans MAE sıfırsa göreli artış tanımsızdır; otomatik terfi yapılmaz.
- İlgili kapsam/ufuk için önceden belirlenen **azami WAPE** ve **azami mutlak bias** sınırlarının ikisini de geçmek. Ürün/yıllık WAPE %30 ve mutlak bias %10; ürün/aylık WAPE %25 ve mutlak bias %5 olarak [D01 kararında](decisions/D01-evaluation-policy.md) belirlendi. Diğer kapsamlar için ayrı karar gerekir; sonuçtan sonra eşik seçilmeyecek.
- Yüksek cirolu ve seyrek segmentlerde kabul edilebilir en büyük bozulmayı önceden kaydetmek. Genel ortalama iyileşmesi tek başına yeterli değil.
- Geliştirme backtestlerinde önerilen dayanıklılık koşulu: yeterli sayıda origin varsa en az üç origin'in en az ikisinde MAE iyileşmesi. Örtüşen pencereler bağımsız örnek sayılmaz; veri bu koşulu karşılamıyorsa kanıt kısıtı açık kalır.
- Kilitli 12 aylık testte kapıların tamamını geçmek; ardından entegrasyon ve geri dönüş doğrulaması. Yeni aday seçmek için testi tekrar tekrar kullanmamak.

İş eşikleri belirlenmeden model araştırması yapılabilir; **varsayılan modele terfi yapılamaz**. Test başarısızsa baseline korunur, bulgu yazılır; aynı test üzerinde ayarlanmış yeni model “bağımsız testten geçti” sayılmaz.

## 3. Aşama ve takip tablosu

Roller önceki plana göre öneridir; kişisel iş yükü taahhüdü değildir. Süreler aktif ekip çalışma günü tahminidir, veri teminini ve resmi teslim takvimini içermez.

| Aşama | Öncelik | Ön koşul | Sorumlu önerisi | Süre | Durum |
|---|---|---|---|---|---|
| D00 Mevcut sürümü ve deney envanterini sabitle | P0 | Yok | Tüm ekip | 1–2 gün | Tamamlandı — [kanıt](evidence/D00-inventory.md) |
| D01 Deney v2 ve kabul protokolü | P0 | D00 | Görkem + Koray | 2–3 gün | DEVAM — [protokol ve eşikler hazır](evidence/D01-protocol.md); gerçek veri/seçim kilidi açık |
| D02 Veri kalitesi ve bağımsız veri | P0 | D01 | Görkem | 3–5 gün + temin | DEVAM — [kalite kanıtı](evidence/D02-data-quality.md); bağımsız veri açık |
| D03 Ortak backtest ve hata analizi | P0 | D01; kesin koşu için D02 | Görkem + Koray | 3–5 gün | DEVAM — [sabit origin altyapısı](evidence/D03-error-analysis.md) |
| D04 Güçlü basit modeller ve sapma düzeltme | P1 | D03 | Görkem | 3–4 gün | Tamamlandı — [tarihsel aday karşılaştırması](evidence/D04-baseline-comparison.md) |
| D05 Özellik ve gelişmiş model deneyleri | P1 | D03–D04 | Görkem | 4–7 gün | DEVAM — [origin özellikleri](evidence/D05-model-comparison.md) |
| D06 Toplam tutarlılığı ve belirsizlik | P2 | D03–D05, yeterli veri | Görkem + Koray | 3–5 gün | DEVAM — [aralık prototipi](evidence/D06-coherence-intervals.md) |
| D07 Kilitli test ve uygulamaya alma | P1 | D02, D04/D05; seçildiyse D06 | Koray + Görkem | 3–5 gün | DEVAM — [mühürlü yıllık koşu](evidence/D07-release-decision.md) |
| D08 Değerlendirme ekranı ve izleme | P1 | D03; yayın için D07 | Elif + Koray | 3–4 gün | DEVAM — [ekran ve izleme](evidence/D08-evaluation-monitoring.md) |
| D09 Regresyon, ekip provası ve teslim | P0 kapanış | D07–D08 veya belgeli baseline kararı | Tüm ekip | 2–3 gün | DEVAM — [regresyon ve restore geçti](evidence/D09-regression.md) |

Asgari kapsam: **D00 → D01 → D02 → D03 → D04 → D07 → D08 → D09**. D05 araştırma bütçesiyle sınırlıdır. D06 yetişmezse ertelenebilir; zorunlu teslimin önüne geçmez.

## 4. Ayrıntılı işler

### D00 — Gerçek başlangıç sürümü

- [x] **D00.01** Kaynak commit'i, çalışma ağacı, paket kilitleri, veri/artifact hash'leri ve mevcut varsayılan modeli envantere yaz.
- [x] **D00.02** F09, medyan, shrinkage, rolling, recency ve M5 sonuçlarını tek tabloya bağla; kullanılan dönemleri ve `keşif / tarihsel test / bağımsız test / demo` statüsünü belirt.
- [x] **D00.03** Haziran–Kasım 2011 dahil daha önce incelenmiş dönemleri “görülmüş” kaydet. Mevcut terfi aracının validation seçimi yapması, tekrar kullanılan testin araştırma açısından yeniden bağımsız olmasını sağlamaz.
- [x] **D00.04** F12/F13 açık işlerini sahipleriyle devral; yeni görevlerin tamamlanma kutularını eski dosyalarla karıştırma.

**Çıktı:** `docs/evidence/D00-inventory.md`. **Kabul:** Her mevcut sonuç kaynak dosyası, hedefi ve ufkuyla izlenebilir; yapılmış deney tekrar yeni başarı diye planlanmaz.

### D01 — Deney v2: aynı ölçüm, dürüst karşılaştırma

- [x] **D01.01** Yeni `docs/contracts/experiment-v2.json` şemasını tanımla: hedef/birim, veri kimliği, tam aylar, train/validation/test, origin'ler, ufuklar, kohort ve özellik sürümü, aday bütçesi, metrikler, kabul eşikleri.
- [ ] **D01.02** Yıllık sabit origin ile aylık güncellenen tahmini ayrı deney kimliklerine ayır. Validation'da seçilen model ve tüm kalibrasyon/ensemble ağırlıklarını testten önce hash ile kilitle. **ENGELLİ — Yıllık ve aylık yürütücü doğrulandı; gerçek seçim mühürlemek için bağımsız veri sözleşmesi gerekli.**
- [ ] **D01.03** Son 12 tam ayı hiç kullanılmamış test olarak ayır. Kohortu geliştirme cutoff'unda sabitle; yeni veya geçmişi kısa serileri ayrı cold-start raporuna al. Yeni serileri sessizce atarak başarıyı yükseltme. **DEVAM — Kohort hash ve cold-start raporu hazır; bağımsız 12 ay için D02.03 gerekiyor.**
- [x] **D01.04** WAPE, bias ve kritik segment toleranslarını kullanım amacıyla birlikte ekip kararına bağla. Araştırma hedefi olarak %5 asgari, %10 ve üzeri göreli MAE azalmasını ek hedef yaz; garanti olarak sunma.
- [x] **D01.05** V1 ile v2 protokollerini ayrı tut; eski model ve sonuçların yeniden okunabilirliğini koruyacak sürümleme tasarımını yaz.

**17 Kasım ilerlemesi:** D01.01/04/05 tamamlandı. D01.02 DEVAM: ayrı kimlikler ve hash kilidi kodu hazır; gerçek validation seçimi D03/D04 sonrasında kilitlenecek. D01.03 ENGELLİ: görülmemiş 36 tam aylık ciro verisi yok / Görkem / D02 veri temini ve manifest. [25 test ve kanıt](evidence/D01-protocol.md).

**Çıktı:** v2 sözleşmesi ve `docs/decisions/D01-evaluation-policy.md`. **Kabul:** Veri ve test sonucunu görmeden seçim kuralları uygulanabilir; eksik iş eşiği yayın kapısını kapatır.

### D02 — Doğruluğun temel girdisi: veri

- [x] **D02.01** Eksik ay/sıfır satış ayrımı, kısmi ay, fiyat-miktar-tutar uyumu, mükerrer şüphesi, para birimi, iptal/iade ve bilinmeyen kimlik paylarını raporla. Aynı görünen işlem satırını iş anahtarı kanıtı olmadan silme.
- [x] **D02.02** Ciro hedefini mevcut pozitif satış politikasıyla sürdür. Net ciro/iade dahil hedef gerekiyorsa ayrı veri sözleşmesi ve model hedefi aç; negatif değerleri mevcut metriklere sessizce sokma.
- [ ] **D02.03** Aynı işletme ve hedef için en az **36 ardışık tam ay**, tercihen **48–60 ay** temin et. Kaynak, lisans/izin, zaman kapsamı, anonimleştirme ve hash manifesti oluştur. 36 ay mevcut yıllık aracın 12+12+12 minimumudur; çok origin ve lag-12 öğrenimi için daha uzun geçmiş tercih edilir. **ENGELLİ — izinli ve kullanılmamış 36+ tam aylık aynı işletme ciro verisi gerekli.**
- [ ] **D02.04** Yeni veride mevcut dört boyutun hangilerinin gerçekten bulunduğunu kaydet. M5'i adet araştırması olarak koru; müşteri kimliği veya ciro varmış gibi dönüştürme. İlişkisiz veri kümelerini uzun geçmiş elde etmek için birleştirme. **ENGELLİ — yeni veri manifesti olmadan boyutlar teyit edilemiyor.**
- [x] **D02.05** Stok, promosyon, fiyat planı ve ürün yaşam döngüsü verisi varsa hangi tarihte bilinebildiğini kaydet. Stok bilgisi yokken sıfır satışın kesin sıfır talep olduğu varsayımını kanıt sayma.

**Çıktı:** `docs/evidence/D02-data-quality.md`, yerel veri manifesti. **Kabul:** Tam ay ve toplam kontrolleri geçer; bağımsız test pencere kaydı vardır.

**Veri bulunamazsa:** D03 altyapısı ve eski veri üzerindeki keşif devam eder. 12 aylık ciro başarısı ve varsayılan model terfisi engelli kalır. Sentetik veri yalnız yazılım testine yarar; gerçek başarı kanıtına dönüşmez.

### D03 — Tek backtest motoru ve hata teşhisi

- [ ] **D03.01** `rolling_revenue.py`, `recency_revenue.py`, `forecast_promotion.py` ve `pooled_experiment.py` içindeki değerlendirme parçalarını ortak arayüze taşı; eski çıktıları regresyon referansı olarak koru. **DEVAM — Ortak eğitim doğrulaması hazır; tüm metrik ve ham çıktı uyarlamaları açık.**
- [x] **D03.02** Her fold'da yalnız origin öncesini kullan: özellik, dönüşüm, entity kodu, segment, kohort, model ve kalibrasyon dahil. Recursive tahminde geleceğin actual'ı yerine önceki tahmini kullan.
- [x] **D03.03** Ham tahmin satırlarını `experiment_id / fold / scope / entity / origin / target_month / horizon / actual / prediction / unit` ile sakla; kişisel kimlik içeren dosyaları Git'e koyma.
- [x] **D03.04** Şirket, ülke, ürün, müşteri; hacim, sıfır oranı, satış sıklığı, seri yaşı ve son satış zamanı dilimlerinde hata raporu üret. Segment sınırlarını eğitimden öğren.
- [x] **D03.05** Toplam mutlak hatanın en büyük bölümünü getiren seri/ayları incele; tek seferlik sipariş, pasifleşme ve fiyat değişimi hipotezlerini veriye bağla. Testte gördüğün hipotezi aynı testte doğrulanmış sayma. **En büyük ürün-ay hataları fatura yoğunluğu ve fiyatla incelendi.** [Kanıt](evidence/historical-accuracy.md).
- [x] **D03.06** Gelecek satırları değiştirmek eğitim özelliklerini değiştirmiyor; eksik/kısmi ay reddediliyor; sıfır payda gerekçeli dönüyor; h=12 içinde actual geri beslenmiyor testlerini ekle.

**Çıktı:** Ortak değerlendirme modülü, `docs/evidence/D03-error-analysis.md`. **Kabul:** En az iki yöntem aynı satırlarda çalışır; elle hesaplanan küçük örnekle metrikler eşleşir; aynı manifest aynı sonuçları üretir.

### D04 — Önce güçlü basit modeller ve toplam sapması

- [x] **D04.01** Mevcut naive, seasonal naive, medyan-12, %25/%75 ve %50/%50 karışımlarını ortak motora al. Son 3/6 ay ortalaması ve mevcut TSB'yi ayrı adaylar olarak kaydet.
- [x] **D04.02** Düzenli şirket/ülke serileri için yeterli geçmişte sönümlü trendli ETS; seyrek ürünler için SBA/TSB karşılaştırmasını küçük ve önceden belirlenmiş aday listesiyle yap. Denenmiş TSB sonucunu yeni bulgu diye sunma. [Kanıt](evidence/D04-baseline-comparison.md).
- [x] **D04.03** Ürün/müşteri bazında serbest model seçmek yerine yeterli örnekli segmentlerde model seçimini dene. Küçük segmentler genel modele dönsün; değerlendirme kapsamı bütün adaylarda aynı kalsın. [Kanıt](evidence/D04-baseline-comparison.md).
- [x] **D04.04** Medyanın eksik tahmin eğilimini, validation üzerinden öğrenilen sınırlı ölçek düzeltmesi veya ortalama/medyan karışımıyla karşılaştır. Kalibrasyonu ayrı validation bölümü ya da zaman sıralı dış-fold tahminleriyle öğren; testte çarpan ayarlama. [Kanıt](evidence/D04-baseline-comparison.md).
- [x] **D04.05** Her aday için MAE–RMSE–bias dengesini raporla; MAE iyileşirken bias kapısını geçen aday yoksa baseline'ı koru. **Gerçek adayların kapı sonucu raporlandı; mevcut yöntem korundu.** [Kanıt](evidence/historical-accuracy.md).

**Çıktı:** `docs/evidence/D04-baseline-comparison.md`, kilitli aday listesi. **Kabul:** En iyi aday kadar başarısız adaylar ve gerekçeleri de kayıtlı; terfi kararı henüz test açılmadan verilmez.

### D05 — Bilgi ekleyen özellikler ve gelişmiş modeller

- [ ] **D05.01** Aylık lag 1/2/3/6/12, geçmiş 3/6/12 ay ortalama-medyan-dağılımı, sıfır oranı, son satıştan geçen süre ve geçen yıl aynı ayı dene. Rolling pencereler hedef ayı dışlar. Lag-12 nedeniyle eğitim satırı kalmayan serileri raporla; 12 aylık ilk eğitimde bu özellik öğrenilemez. **DEVAM — Özellikler ve lag-12 kapsam sayımı hazır; model deneyi açık.**
- [x] **D05.02** Mevcut günlük 7/14/28/56 gün sinyallerini kısa ufuk adayına taşı. Yıllık ufukta gelecekteki gerçek günlük aktiviteyi kullanma; origin'de bilinen sinyal veya ayrı tahmin gerektiren değişken olarak ele al.
- [ ] **D05.03** Pooled XGBoost'u zengin özelliklerle yeniden karşılaştır. İlk turda en çok 12 önceden kaydedilmiş ayar kullan; erken durdurma iç zaman validation'ında olsun. Bütçe aşımını yeni deney sürümüyle gerekçelendir.
- [x] **D05.04** Recursive ile doğrudan h=1…12 tahminini karşılaştır; direct model eğitim satırında hedef tarihin fold eğitim sınırını geçmediğini doğrula. Yeterli örnek yoksa direct yöntemi uygun değil olarak kaydet. **h=1–6 karşılaştırıldı; h=12 için eğitim örneği yok.** [Kanıt](evidence/historical-accuracy.md).
- [ ] **D05.05** Seyrek satışlarda mevcut iki aşamalı yaklaşımın `P(satış) × beklenen pozitif tutar` sürümünü, olasılık eşikli sürümüyle karşılaştır. Eşikle sıfırlamanın toplamı düşürme etkisini ölç; olasılık kalibrasyonunu geliştirme verisiyle sınırla. **DEVAM — Beklenen pozitif tutar adayı ve eşik etkisi raporu hazır; gerçek koşu açık.**
- [x] **D05.06** Özellik gruplarını tek tek çıkararak katkıyı ölç. Fiyat/promosyon yalnız origin'de biliniyorsa kullanılabilir. `log1p` gibi dönüşümlerde geri dönüş sapmasını ayrıca ölç. **Dört özellik grubu ve log geri dönüş sapması ölçüldü.** [Kanıt](evidence/historical-accuracy.md).

**Çıktı:** `docs/evidence/D05-model-comparison.md`, özellik ve model sürümleri. **Kabul:** Aday D04 kazananına karşı ek fayda gösterir; süre/bellek ölçümü ve leakage testleri vardır. İyileşme yoksa model karmaşıklığı eklenmez.

### D06 — Tutarlı toplamlar ve tahmin aralıkları (isteğe bağlı)

- [x] **D06.01** Önce şirket–ülke toplamını uzlaştırmayı dene. Ürün, müşteri ve ülke birbirinin alt seviyesi değildir; çapraz boyutlardır. Üç grubun toplamını üst üste ekleme. Uygun kohortun dışında kalan seriler ve bilinmeyenler için bakiye grubu tanımla.
- [x] **D06.02** Basit bottom-up veya geçmiş pay dağıtımıyla başla; hata kovaryansı için yeterli geçmiş varsa shrinkage MinT'yi araştır. Tutarlılık sağlanmasının doğruluğu otomatik artırmadığını ayrı ölç.
- [x] **D06.03** Validation/backtest hatalarıyla ufuk bazlı %80/%95 tahmin aralığı üret; coverage ve genişliği ayrı ölç. Az örnekli veya değişen dağılımlı segmentlerde kalibrasyon sınırını belirt. **h=1 için gerçek validation kalibrasyonu ve sonraki gözlenen kapsama raporlandı.** [Kanıt](evidence/historical-accuracy.md).

**Çıktı:** `docs/evidence/D06-coherence-intervals.md`. **Kabul:** Toplamlar doğru kapsama eşleşir; aralık kalibrasyonu testten öğrenilmez; gözlenen kapsama nominal oranla birlikte gösterilir.

### D07 — Tek seferlik test ve sürümlü yayın

- [ ] **D07.01** Validation kazananını, özellikleri, kalibrasyonu, kod/veri hash'ini ve eşikleri ayrı seçim artifact'ına kilitle. Mevcut `forecast_promotion.py` değerlendirmesini bu iki aşamalı iş akışına genişlet; v1 çıktılarının üzerine yazma. **ENGELLİ — Kilit ve veri/hash kontrolleri çalışıyor; gerçek seçim için bağımsız veri sözleşmesi gerekli.**
- [ ] **D07.02** Yeni 12 aylık testte yalnız kilitli aday ve referansları skorla. Başarısızlıkta nedenini yaz ve modeli terfi ettirme; yeni geliştirme döngüsü yeni görülmemiş test gerektirir. **ENGELLİ — Kilitli akış doğrulandı; kullanılmamış 12 tam ay bulunmadığı için test açılmadı.**
- [ ] **D07.03** `forecast_jobs.py` içindeki sabit `experiment-v1.json` kullanımını sürümlü deney yükleyicisine dönüştür. API doğrulaması, worker, artifact şeması, model seçimi ve değerlendirme endpoint'ini birlikte güncelle. **DEVAM — V2 artifact üretimi ve worker doğrulaması sentetik testte geçti; izinli ürün/GBP test sonucu ve v2 yayın kaydı açık.**
- [ ] **D07.04** Yeni model için refit, serialize/load, tahmin tekrar üretimi, checksum, scope/target/veri eşleşmesi ve yeni entity fallback davranışını doğrula. Eski ModelVersion kayıtlarını değiştirme.
- [ ] **D07.05** Önce deneysel seçenek olarak yayınla; kabul kapısı geçerse kapsam/ufuk bazında varsayılan yap. Eski modele dönüş ve kayıtlı tahminlerin değişmeden okunmasını test et.

**Çıktı:** `docs/evidence/D07-release-decision.md`, seçim/test artifact'ları, yeni ModelVersion. **Kabul:** Sayısal kapılar ve entegrasyon birlikte geçer; aksi durumda belgeli baseline kararı da geçerli sonuçtur.

### D08 — Sonuçları anlaşılır göstermek ve izlemek

- [ ] **D08.01** Ekrana MAE, RMSE, WAPE, bias, ufuk, birim, seri sayısı ve kapsama ekle. “Keşif”, “bağımsız test”, “demo” etiketleri API'deki deney kaydından gelsin. **DEVAM — V1 etiketleri ve yeni WAPE/bias alanları canlı ekranda; kapsama bağlantısı açık.**
- [ ] **D08.02** Mevcut yöntemle adayın aynı dönem karşılaştırmasını ve segment kayıplarını göster. Sıfır paydada `0%` yerine gerekçe göster; “12 aylık medyan” model adını 12 aylık test başarısıyla karıştırma. **DEVAM — Sıfır payda gerekçesi ekranda; yayınlanabilir segment karşılaştırması açık.**
- [x] **D08.03** Yeni ay kapanınca orijinal tahminleri gerçekleşenlerle eşleştiren rapor oluştur. Veri revizyonunu ayrı snapshot olarak tut; geçmiş tahmini yeniden yazma. **Kapanış sonrası API dışa aktarımı ve sürümlü yerel rapor.**
- [x] **D08.04** Eksik ay, WAPE/bias eşiği aşımı ve yeni seri payı artışında inceleme kaydı üret. Otomatik yeniden eğitim ve otomatik terfiyi ilk sürüm kapsamına alma. **Yerel izleme raporu inceleme kayıtlarını üretir.**

**Çıktı:** Değerlendirme ekranı, izleme raporu, UI kanıtları. **Kabul:** Grafik/tablo aynı API değerlerini kullanır; ayrı ufuk veya hedeflerin başarıları tek yüzdeye karışmaz.

### D09 — Kapanış ve teslim

- [x] **D09.01** Değişen modüllerin birim/entegrasyon testleri, backend kontrolleri, frontend build ve ilgili uçtan uca akışlarını çalıştır. Eski tahmin okuma, hata yolları ve restore davranışını doğrula.
- [ ] **D09.02** Başka ekip üyesiyle temiz kurulum ve süre tutulan demo yap; eski F12.07/F12.09 açıklarını kanıtla kapat.
- [ ] **D09.03** Rapor/sunumda başlangıç–sonuç, görülmüş dönemler, bağımsız test, başarısız adaylar ve veri kısıtlarını açıkla. RAD/SDD'de değişen model, metrik ve sürüm sözleşmelerini güncelle.
- [ ] **D09.04** Resmi teslim tarihi/RAD sürümü teyidini ve ekip anlatım provasını tamamla; kaynak sürümü ve kuruma teslim kaydını ilişkilendir.

**Kabul:** Seçilen yöntemin nedenini, faydasını ve sınırını ekip açıklayabilir; yeni başarı iddiaları kayıtlı ölçümlerle desteklenir.

## 5. İlk beş çalışma günü

| Gün | Somut çalışma | Gün sonu çıktısı |
|---|---|---|
| 1 | D00 envanteri, görülmüş dönemler, mevcut model ve açık teslim işleri | Başlangıç raporu; yapılmış deneyleri tekrar etmeyen aday listesi |
| 2 | D01 sözleşmesi ve iş eşikleri; veri temin talebini başlat | Deney v2 taslağı, karar sahipleri ve açık eşikler |
| 3 | Mevcut veride D02 kalite raporu; yeni verinin kapsam/uygunluk incelemesi | Veri kararı veya açık engel ve sahibi |
| 4 | D03 ortak metrik/tahmin satırı şeması ve leakage testleri | Küçük fixture üzerinde doğrulanmış backtest |
| 5 | Seasonal naive ve medyanı aynı motorda karşılaştır; hata segmentlerini çıkar | İlk D03 raporu, D04 deney sırası |

Yeni veri yoksa 5. gün raporu açıkça keşif olarak kalır. Sonraki plan veri erişimi ve testin gerçekten bağımsızlığı görüldükten sonra tarihlendirilir. Resmi teslim yaklaşırsa D05/D06 daraltılır; değerlendirme dürüstlüğü ve teslim kontrolleri daraltılmaz.

## 6. Çalışma düzeni ve tamamlanma tanımı

- `[ ]` açık, `[x]` tamamlandı. Devam eden işe `DEVAM`; bloke işe `ENGELLİ: neden / sahibi / çözüm adımı` ekle.
- Her çalışma sonunda ilgili kutuyu, aşama tablosunu ve aşağıdaki oturum kaydını güncelle. Kodun yazılması tek başına tamamlanma değildir; kabul koşulu ve kanıt bağlantısı gerekir.
- Deneyler `artifacts/evaluations/v2/<experiment-id>/` altında yeni dizine yazılır; ham veri ve kişisel kimlikler Git'e girmez. Özetler `docs/evidence/Dxx-*.md` içinde tutulur.
- Her deneyde kod commit'i + varsa çalışma farkı, veri hash'i, konfigürasyon hash'i, seed, bağımlılıklar, süre, başarısız koşular ve aday sayısı kaydedilir.
- Aynı test üzerinde yeni model ayarlaması yapılırsa testin statüsü görülmüş veri olarak değiştirilir. Önceki skor silinmez.
- Daha büyük XGBoost taraması, LSTM/Transformer, dışsal ekonomik veri, ERP bağlantısı ve bulut altyapısı bu ilk doğruluk döngüsünün zorunlu işi değildir. Ancak somut hata analizi ve veri gerekçesiyle yeni iş açılır.

| Tarih | İş | Yapılan / karar | Kanıt | Sonraki adım |
|---|---|---|---|---|
| 23 Kasım 2026 | D04.02–04 | Gerçek tarihsel aday, segment ve medyan kalibrasyonu karşılaştırmaları tamamlandı. | [D04](evidence/D04-baseline-comparison.md) | Varsayılan yöntem korundu |
| 23 Kasım 2026 | D07.03/04 | Başarılı test makbuzu doğrulaması ve mühürlü kohorttan yerel v2 refit paketi eklendi. | [D07](evidence/D07-release-decision.md) | Gerçek test ve üretim kaydı |
| 23 Kasım 2026 | D01.03, D07.02 | Ürün/GBP plan hazırlama ve örtüşen test aylarını engelleyen ortak yerel defter eklendi; Dominick’s kullanılan dönemleri sicile işlendi. | [Hazırlık ve kilit](evidence/D07-release-decision.md) | İzinli ürün/GBP snapshot |
| 23 Kasım 2026 | D02.03/04, D07.01/02 (ayrı USD araştırması) | Dominick’s günlük market satışlarında 36 tam ay doğrulandı; 12 aylık seçim öncesi ayrılan test ilk kez skorlandı. Ürün/GBP yayın koşulu ayrı. | [USD deneyi](evidence/dominicks-usd-holdout.md) | Ürün/GBP veya eşdeğer kapsam için ayrı veri kararı |
| 23 Kasım 2026 | D03.05, D04.05, D05.04/06, D06.03, D07.03 | 2.403 üründe gerçek tarihsel deneyler ve kayıtlı sözleşmeye bağlı worker. Beş kabul koşulu doğrulandı. | [Tarihsel deney](evidence/historical-accuracy.md) | Bağımsız veri ve v2 yayın artifact doğrulaması |
| 23 Kasım 2026 | D01.02, D03.05, D04.05, D05.04/06, D06.03, D07.01–03, D08.04 | Aylık mühürlü test, hata ve aralık raporu, validation kapıları, doğrudan/recursive adaylar, özellik çıkarımı, sürümlü sözleşme ve inceleme kaydı. | [D05](evidence/D05-model-comparison.md), [D07](evidence/D07-release-decision.md), [D08](evidence/D08-evaluation-monitoring.md) | Gerçek veri ve v2 worker entegrasyonu |
| 23 Kasım 2026 | D01.02/03, D03.01, D05.05, D07.01/02, D08.01–04 | Kohort ve mühürlü yıllık koşu, ortak oran metrikleri, seyrek aday çıktısı, API ve yerel izleme. | [D07](evidence/D07-release-decision.md), [D08](evidence/D08-evaluation-monitoring.md) | Bağımsız veri ve üretim bağlantısı |
| 23 Kasım 2026 | D09.01 | PostgreSQL dahil 98 backend testi, 6 sözleşme testi ve 9 tarayıcı testi geçti. Derleme başarılı; restore sonrası kayıtlı tahmin aynı. | [D09](evidence/D09-regression.md) | Ekip provası ve teslim teyidi |
| 23 Kasım 2026 | D03.01/02, D04.02–04, D05.01/02, D06.01/02 | Ortak origin doğrulaması, adaylar, validation politikaları, özellikler ve şirket–ülke uzlaştırması. | [D03](evidence/D03-error-analysis.md), [D04](evidence/D04-baseline-comparison.md), [D05](evidence/D05-model-comparison.md), [D06](evidence/D06-coherence-intervals.md) | Gerçek veri koşusu ve kalan ortak metrik uyarlaması |
| 23 Kasım 2026 | D03.03–05, D04.05, D06.03 | Yerel çıktı, eğitim segmentleri, hata yoğunlaşması, validation kapısı ve ufuk aralıkları. 72 test geçti; 22 DB testi atlandı. | [D03](evidence/D03-error-analysis.md), [D04](evidence/D04-baseline-comparison.md), [D06](evidence/D06-coherence-intervals.md) | Gerçek veri koşusu ve kalibrasyon |
| 23 Kasım 2026 | D04.01 | Sekiz basit aday ortak fold üzerinde karşılaştırılabiliyor. 69 backend testi geçti, 22 DB testi atlandı. | [D04](evidence/D04-baseline-comparison.md) | Gerçek veri ve aday sıralaması |
| 23 Kasım 2026 | D03.01–03 altyapı, D03.06 | Sabit origin satır üretimi, terfi entegrasyonu ve sentetik regresyonlar. 7 hedefli test geçti. | [D03](evidence/D03-error-analysis.md) | Ortak adaylar ve diğer deneylerin entegrasyonu |
| 17 Kasım 2026 | D01.01/04/05; D01.02 altyapı | V2 sözleşmesi, görülmüş dönem kaydı, protokol doğrulayıcı ve seçim mührü eklendi. Kullanıcı yetkisiyle ürün yıllık/aylık kabul sınırları belirlendi. 25 test geçti; DB ortak fixture yüklemesi Windows DLL politikası nedeniyle atlandı. | [D01 kanıtı](evidence/D01-protocol.md) | D02 kalite/bağımsız veri; D03 ortak değerlendirme |
| 17 Kasım 2026 | D00.01–04 | Başlangıç commit/çalışma ağacı ve 78 dosya hash envanteri alındı; deneyler, görülmüş dönemler ve açık teslim işleri kaydedildi. Envanter kontrolleri ve Ruff geçti; model eğitilmedi. | [D00 envanteri](evidence/D00-inventory.md) | D01 v2 sözleşmesi ve kabul politikası |
| 17 Kasım 2026 | Plan 2.0 | Eski plan, kaynak kodu ve F09 sonrası deneyler incelendi; yeni takip planı oluşturuldu | Bu belge ve aşağıdaki kaynaklar | D00.01 ile başlangıç envanteri |

## 7. Kaynaklar ve karar dayanağı

Proje bulgularının kaynağı bölüm 1'deki yerel kanıtlar ile `backend/app/pooled_features.py`, `baselines.py`, `forecast_jobs.py`, `forecast_promotion.py` ve `docs/contracts/experiment-v1.json` dosyalarıdır. Mevcut kodda v1 tarihleri sabittir; yalnız yeni veri yüklemek v2 değerlendirme protokolünü uygulamaya kazandırmaz.

Zaman sıralı değerlendirme, çok adımlı ufuk ve metriklerin farklı amaçlarını ayırma yaklaşımı [Forecasting: Principles and Practice, bölüm 5](https://otexts.com/fpp3/toolbox.html) ile uyumludur. D01'deki sayısal kapılar ve iş paketleri bu proje için öneridir; kaynaktan alınmış evrensel başarı eşikleri değildir.

Toplam tutarlılığı planında hiyerarşik ve çapraz grupları ayırmak için [Forecasting: Principles and Practice, bölüm 11](https://otexts.com/fpp3/hierarchical-forecasting.html) temel alınmıştır. Buradaki dört kapsamın nasıl eşleneceği D06'da proje verisiyle doğrulanacaktır. Dış kaynaklar 17 Kasım 2026 tarihinde kontrol edildi.

| 21 Kasım 2026 | D02.01 | Salt okunur kalite aracı; mevcut veride hash, toplam, eksik kimlik ve mükerrer şüphesi raporu. 15 test geçti. | [D02](evidence/D02-data-quality.md) | D02.02 pozitif satış politikası |


| 21 Kasım 2026 | D02.02 | Pozitif satış politikası ve net ciro reddi regresyonları; 22 test geçti. | [D02](evidence/D02-data-quality.md) | D02.03 bağımsız veri; D02.04 boyutlar |


| 21 Kasım 2026 | D02.05 | Mevcut kaynakta dışsal alanlar ve bilinebilirlik sınırı hash bağlı kayda alındı; stok/promosyon/planlanan fiyat/yaşam döngüsü yok. | [D02](evidence/D02-data-quality.md) | D02.03/04 yeni veri; D03 ortak motor |

