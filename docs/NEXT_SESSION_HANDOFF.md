# ASTRA · yeni oturum

## Uygulama devri · 16 Aralık 2026

Araştırma temel sürümü 40968d4. AutoML değişiklikleri çalışma ağacında. Önceden var olan değişiklikleri koru. Push yapılmadı. Aşağıdaki 15 Aralık araştırma notu tarihsel kayıttır.

- [Mimari](AUTOML_ARCHITECTURE.md), [20 aday](AUTOML_MODEL_REGISTRY.md), [karar kuralları](AUTOML_SELECTION_POLICY.md), [doğrulama](AUTOML_VALIDATION_REPORT.md) ve [kurulum](REPRODUCIBILITY.md) ile başla.
- 007 göçü, automl-v1 iş akışı ve web profili birlikte kullanılmalı. Klasik akış ve F09 korundu. 156 backend ve 18 Chrome testi geçti. Kısa Online Retail II tarihçesi tek başlangıç sağlar. Dört örnek seride yeni terfi yok.
- Son temiz denemede Compose proje adı automlcleanrelease, web portu 15382, API portu 18382. Bu test ortamı ayrı bir kopyadır. Yeni geliştirmeleri depo kökünden yeniden derle. Aktif model dosyaları ve veritabanı birlikte korunmalıdır.
- Bir sonraki bilimsel adım yeni bir kaynak için önceden kilitlenmiş bağımsız dönem ve D01 segment kontrolleridir. Yeni satışlar geldiğinde aynı kaynak kimliğini kullan. Mevcut tek seri eşiği tüm kataloğa genellenemez. Kapalı yılları açma.

## Güncel devir · 15 Aralık 2026 · deney 42 sonrasında

**Önce bu bölümü oku.** Aşağıdaki eski oturum notlarındaki HEAD, kapalı yıllar ve sıradaki deney bilgileri tarihsel kayıttır. Devir anında main üzerinde HEAD df2b94f. ASTRA çalışmalarının önemli bölümü commit edilmemiş durumda. Yerel dosyaları ve izlenmeyen betikleri koru. Ham veri, deney çıktıları ve yerel değişiklikler GitHub kopyasında eksik olabilir. Yeni push talimatı yok.

1. Proje kökünde git status -sb ve git log -3 --oneline çalıştır. [Durum](RESEARCH_PROGRESS.md), [deney kaydı](EXPERIMENT_REGISTRY.md), [model tablosu](MODEL_LEADERBOARD.md), [D01](decisions/D01-evaluation-policy.md), [v2 taslağı](contracts/experiment-v2.json), [görülmüş dönemler](contracts/seen-periods-v2.json) ve [özellik erişimi](contracts/feature-availability-v1.json) ile başla. Araştırma hedefleriyle resmi kabul sözleşmesini ayrı raporla.
2. Sonuç sırası [31–32](ASTRA_PLAN_RESULTS.md), [33–35](ASTRA_RIVAL_RESULTS.md), [36–39](ASTRA_PHASE36_RESULTS.md), [40–42](ASTRA_STORE40_RESULTS.md). Son deney CER-FOOTPRINT-42. Üretim varsayılanı korunuyor. Online Retail II GBP ürünlerinde kilitli seçim seasonal_naive, 24 tam ay görülmüş. [GBP sınırları](ASTRA_VARIANCE_RESULTS.md). Başka piyasa sonucuyla değiştirme.
3. Dominick’s gevrek USD araştırmasında own, CER-PHASE-36 içindeki ürünün kendi geçmiş döngülerini kullanan ablasyon. 194 sabit UPC, 29 örtüşen başlangıç, 67.512 tahmin, 52.938 ölçülebilen hücre. WAPE %31,992, birleşik bias −%11,20, middle karşısında MAE kazancı %1,30, RMSE 12.822,71 USD. WAPE ≤ %30 geçişi 0/29. Tek Temmuz 1992 geçişi reach modeline ait. Gerçekleşen fiyat ve kampanyalarla %27,93 ve gerçek sıçrama zamanıyla %23,95 yalnız bilgi değeri tanıları.
4. Iowa 2021 kullanıldı, ayara sokma. 2022 ve sonrası kapalı. [UK MMO](ASTRA_MMO_RESULTS.md) geliştirmede yalnız data/raw/uk-mmo/development/monthly_2012_2023.csv kullanılacak. 2024 doğrulamada tüketildi, 2025 satış tutarları kapalı. Ham dosyada birlikte bulunuyorlar. Yeni kaynağın son 12 ayını seçim bitene dek kapalı tut. Dominick’s yalnız akademik araştırma içindir.
5. Sıradaki öneri, deney 43 öncesi tahmin anında arşivlenmiş kampanya, fiyat veya açık sipariş kayıtlarını araştır. Öncelik en az 36 tam aylık GBP perakende SKU cirosu ve kayıt zamanları. Kaynak bulunmazsa mevcut veride yeni ve önceden kayda alınmış bir hipotez seç. Örneğin aynı mağazalarda kampanyadan sonraki satış düşüşünün zamanlamasını geçmiş olaylara göre tahmin et. Önce geçmiş çalışmalarda denenip denenmediğini kontrol et. Gelecekteki SALE, PRICE, MOVE veya mağaza kapsamını tahmine verme. Sırf hedef için görülen yıllara yeniden ayar yapma.

### Yerel doğrulama

PowerShell ile proje kökünden çalıştır. Test kapsamı araştırma betikleri ve v2 sözleşmesidir.

    $env:PYTHONPATH='backend;scripts'
    $env:OPENBLAS_NUM_THREADS='1'
    $env:OMP_NUM_THREADS='2'
    & backend/.venv/Scripts/python.exe -m pytest -q scripts backend/tests/test_experiment_v2.py

Yerel kök artifacts/evaluations/astra. Karşılaştırma dizinleri phase36/101ef3804fbd1610, store40/c77d4209e6f93bb7, traffic41/7cabfc6a69c257d4 ve footprint42/b7d0f350da596fb8. Dört audit.json içindeki dosya SHA-256 kayıtları ve görülen dönemlerin kanıt bağlantıları 15 Aralık'ta doğrulandı. Önce board.csv ve origins.csv dosyalarını oku. Eski deneylerin kaynak kodunu değiştirmek özetleri geçersiz kılabilir. Yeni deneyi ayrı betik ve dizinde tut.

## Arşiv · önceki oturumların notları

Önce git status -sb ve [durumu](RESEARCH_PROGRESS.md) oku. HEAD 95d89ca tabanındaki commit edilmemiş kullanıcı betiklerini, özellikle cereal_stability ve cereal_spikes dosyalarını koru. [Deney dizinleri](EXPERIMENT_REGISTRY.md) yereldir. Görülmüş yıllar 2012–2020. 2017 ilk adayda başarısız oldu. Etiketlerini yeniden seçime sokma. 2018–2020 sonuçlarını yeni bağımsız test sayma. 2021 ve sonrasını bu seride yeni aday seçmek için açma.

## Yerel doğrulama

Proje kökünde PowerShell ile mevcut kayıtlar için aşağıdaki komutlar çalışır. Özellikle kilitli girdi dosyalarını tekrar oluşturma. Oluşturma tarihleri ve süreler değişirse hash kontrolü durur.

~~~powershell
$env:PYTHONPATH='backend;scripts'
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='2'
$py='backend/.venv/Scripts/python.exe'
$root='artifacts/evaluations/astra'
$iowa="$root/iowa/fd75c880df1b6004"
& $py -m pytest -q scripts/test_astra_cereal.py scripts/test_astra_followup.py backend/tests/test_astra_research.py
& $py scripts/astra_verified_run.py $iowa
~~~

Yeni bir çalışma dizininde önce ham dosya özetlerini karşılaştır. CER-DIST-01 için astra_cereal.py, ardından astra_report.py ile üretilen dizin. CER-MIX-02 için astra_mix.py aynı üst dizinle, ardından astra_compare.py yeni alt koşu yoluyla çalışır. Iowa için astra_iowa_data.py 2012 2013 2014 2015 2016, sonra astra_iowa.py, astra_compare.py ve astra_oof.py kullanılır. Son ikisi Iowa deney yolunu alır. astra_lock.py yeni kör kilit içindir, mevcut klasörde tekrar çağırma. astra_forward.py aynı Iowa yoluyla her çağrıda sıradaki tahmini kilitler. Üç kilitten sonra 2020 tekrarları için yalnız doğrulanmış kopyayı kullanan astra_verified_run.py çalışır. astra_verify_export.py ham 2020 ZIP'inden o kopyayı ilk kez üretir. astra_export.py dört modeli yeniden eğitip 2018–2020 tahminlerini birebir kontrol eder. Kilitli mevcut kayıtları başka sürümlerle karıştırma.

## Uygulama ve geri dönüş

Yalnız yerel araştırma için, kökten başlatılan API'de MODEL_ARTIFACT_DIR varsayılanı artifacts/models. Bu kökte astra-iowa/2021.json, weights.npz ve 2018–2021 UBJ dosyaları var. USD toptan tutarlar iki ondalığa yuvarlandı. 2021 tamamen tahmin, en son girdi Aralık 2020. Ayrı araştırma uç noktası üretim kuyruğuna yazmaz.

~~~powershell
$env:ASTRA_IOWA_2021_SHA256='5d7083d7640e85ab4a2375dbb4f8ca829e58aacc623b7198ed2b8f7d84af9454'
& $py -m uvicorn app.main:app --host 127.0.0.1 --port 8000
~~~

GET /api/v1/research/iowa/2021/{item} sabit ürün başına 12 nokta döndürür. Kapsam dışına 404, bozuk dosyaya 503. Özelliği kaldırmak için ilgili ortam değişkenini kaldırıp API'yi yeniden başlat. Varsayılan kapalı. Canlı fiyat, stok ve kampanya entegrasyonu yok.

## Sonraki bilimsel adım

Yeni ürünleri ayrı dondurulmuş kohortta ve kayıtsız ayların yorumunu bağımsız mağaza kapsamıyla incele. Genişleyen ürün evreni için ayrı protokol gerekli. GBP hedefinde ek veri önceliği aynı işletmede en az 36 tam ay ve tahmin anında yayın tarihi olan fiyat, kampanya, stok veya açık siparişler. Gelecekte oluşturulmuş Iowa arşivini 2011 GBP ya da 1990'lar WCER eğitimine ekleme. Eşit maliyetli aktarım için önce veri erişim zamanı ve birim uyuşmasını kanıtla.

## 14 Aralık · katalog deneyi

[Sonuç ve kısıtlar](ASTRA_CATALOG_RESULTS.md). Yukarıdaki Python ortamı ve proje kökü ile devam komutları aşağıdadır. İlk veri hazırlama için astra_catalog_data.py ve astra_store_history.py kullanıldı. Yerel özetler hazır. İlk iki model komutu mevcut tamamlanmış başlangıçları atlar.

~~~powershell
$catalog='artifacts/evaluations/astra/iowa/catalog/916443175de916e2'
$repeat='artifacts/evaluations/astra/iowa/catalog/repeat/dd8e91eaa7fd2dcb'
& $py scripts/astra_catalog.py
& $py scripts/astra_catalog_report.py $catalog
& $py scripts/astra_repeat.py $catalog
& $py scripts/astra_catalog_limits.py $repeat
& $py scripts/astra_catalog_check.py $catalog $repeat
& $py -m pytest -q scripts
~~~

Bir sonraki deney için yalnız tahmin anında mevcut aylık ürün dağıtım bilgisi veya ayrı geçmişte öğrenilen yeni zamanlama sinyali düşünülmeli. Aynı yılları tekrar bağımsız sayma.

## 14 Aralık · zamanlama ve bütçe deneylerini doğrulama

[Özet](ASTRA_TIMING_RESULTS.md). Önceki PowerShell değişkenleriyle proje kökünden çalıştır. Geçmiş aylık kategori etiketlerini gerektiğinde scripts/astra_timing_data.py üretir. İki eski katalog klasörü ve IA-REPEAT-05 mağaza özellikleri yerel diskte kalmalıdır.

~~~powershell
$timing='artifacts/evaluations/astra/iowa/catalog/timing/47389417877c2a6f'
$risk='artifacts/evaluations/astra/iowa/catalog/timing/c3b21ba778e05ed3'
$gbp='artifacts/evaluations/astra/gbp/cbb6211b80d62e85'
& $py scripts/astra_timing.py $catalog
& $py scripts/astra_timing_diagnostics.py $timing
& $py scripts/astra_risk.py $timing $repeat
& $py scripts/astra_gbp.py
& $py scripts/astra_risk_check.py $risk $gbp
& $py -m pytest -q scripts
~~~

Kod özeti değişirse koşu yolu da değişir. Önceki yolu yeni çıktıyla karıştırma. İlk kategori hazırlığında pandas reindex ile boş metin doldurmada gelecek sürüm uyumluluk uyarısı görüldü. Yeni sürümde yalnız iki metin sütununu reindex öncesi seçip yeni koşunun sonuçlarını karşılaştır. Bir sonraki araştırma için önceden kaydedilmiş sipariş ve dağıtım takvimi veya daha uzun geçmiş gerekli. 2021 ve sonrası kapalı.

## [GBP-BULK-09 ve DC-OPEN-10](ASTRA_BULK_RESULTS.md) · 14 Aralık 2026

Tekrar üretim komutları raporda. Yeni öncelik tarihsel ürün kapsamı ve kod değişim kayıtları. Aynı GBP yılında eşik taraması yapma. Iowa 2021 ve sonrası kapalı. Yeni model devreye alınmadı.

[IA-FAMILY-11](ASTRA_FAMILY_RESULTS.md) · Iowa 2018–2020 geliştirme. iowa/catalog/family/29bc475854e15887. Karma kayıpta ek ürün WAPE %47,03, risk_mix %45,51. RMSE koruması sağlanmadı. Ret. 2013 iç başlangıçlarında sonradan belirlenen grup yerine o gün bilinen tüm kodlar alındı. 2021 kapalı.

## [Iowa 12–16 · 14 Aralık 2026](ASTRA_RECURRENCE_RESULTS.md)

IA-RECURRENCE-15 ve IA-INTERVAL-16 tamamlandı. Kayıtlar EXPERIMENT_REGISTRY.md içinde. 2021 kapalı. Yeni veri olmadan 2020 için özel ayar yapma. Üretime geçiş veya push yapılmadı.

## [IA-LOCK-17 · 14 Aralık 2026](ASTRA_2021_RESULTS.md)

Önceki 2021 kapalı kaydı güncelliğini yitirdi. 2021 tüketildi, ayar ve seçim yasak. 2022+ kapalı. Aday reddedildi. Yerel lock17 klasörünü koru.

## [Iowa 18–20 · 14 Aralık 2026](ASTRA_ANNUAL_RESULTS.md)

IA-18–20 tamamlandı. Fiyat penceresi taraması yapma. Dağıtım bilgisinin tahmin öncesi erişimini araştır. 2021 tüketildi, 2022+ kapalı. Üretim değişmedi.

## [Iowa 21–22 · 14 Aralık 2026](ASTRA_ADOPTION_RESULTS.md)

IA-21 ve IA-22 elendi. 2021 tüketildi, 2022+ kapalı. Düzenli eski ürünlerin hata payı yaklaşık %84. Mağaza bazlı siparişlerin öne çekilmesini araştır.

## [Iowa 23–25 · 14 Aralık 2026](ASTRA_PULSE_RESULTS.md)

IA-23–25 elendi. Yeni ortak çarpan taraması için dayanak yok. Tarihli tedarikçi duyurularını ve ürün kapsamını araştır. 2021 tüketildi, 2022+ kapalı.

## [Iowa 26–27 · 14 Aralık 2026](ASTRA_QUANTITY_RESULTS.md)

IA-26/27 elendi. Sonradan görülen %1 grubuna eşik ayarlama. Geçmiş iç tahminlerden öğrenilen hata varyansıyla profil değişimini sınamak mümkün. 2021 tüketildi, 2022+ kapalı.

## 14 Aralık 2026 · 28–30 ve UK MMO

Geliştirmede yalnız data/raw/uk-mmo/development/monthly_2012_2023.csv kullan. MMO 2024 tekrar seçime kapalı, 2025 saklı. Iowa 2021 kullanıldı, sonraki yılları açma. Yeni uzun GBP perakende geçmişi olmadan Online Retail II için bağımsız yıllık test yok.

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
