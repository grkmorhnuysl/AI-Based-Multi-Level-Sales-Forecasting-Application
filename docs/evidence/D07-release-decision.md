# D07 — Seçim ve test yürütücüsü

`python -m app.sealed_backtest select PLAN SEEN CSV PROFILE RUN_DIR PROVENANCE`
önce planın test açma önkoşullarını doğrular. PLAN tek deney nesnesidir.
PROVENANCE, D01 seçim sözleşmesindeki commit, çalışma ağacı ve bağımlılık
kilidi değerlerini içerir. Bu değerler çağıranın kaydıdır. Araç plan,
profil, kanonik veri ve eğitimde dondurulan kohortun hash'lerini kontrol
eder. Seçim yalnız validation satırlarını kullanır.

Aynı argümanlarla `test` ayrı çalıştırılır. Kilitli yöntem ve referanslar
skorlanır. Aynı koşu dizininde test ikinci kez açılamaz. Başarısız bir
deneme de incelemeye açık bir makbuz bırakır. Makbuz yerel denetim
kaydıdır ve kopyalanmış dizinleri veya farklı kullanıcıları kapsamaz.
Kritik segmentler geliştirme penceresindeki medyan sınırlarının üstünden
tanımlanır. Boş segment veya sıfır referans hatası otomatik geçişi engeller.
Rapor model yayınlamaz.

Sentetik 36 aylık fixture seçimi, testi ve tekrar koşu reddini doğruladı.
Gerçek veri ve worker/API model yayın bağlantısı açık.

23 Kasım güncellemesi. Aynı CLI artık rolling origin planını da destekler.
Yıllık koşuda tek origin, aylık koşuda her kapanışta h=1 kullanılır.
Validation seçimi MAE/RMSE/WAPE/bias kapısını geçemeyen adayları eler.
Kilitli test raporu seçilen model için ufuk bazlı aralık kapsamasını ve
mutlak hatanın ay bazında dağılımını içerir. Aralık kalibrasyonu validation
artıklarından gelir; gerçek testten parametre öğrenilmez.
Üretim API'si sürümlü sözleşme kayıt defterinden okur. Kayıt defterinde
yalnız v1 yayında; v2 model artifact ve worker desteği açık.

V2 artifact hazırlığı: mühürlü test çıktısı seçim hash'ini taşır.
Deneysel artifact üreticisi aynı mühür ve altı kabul kontrolünün tamamını
doğrular; refit bitişi kilitli test sonuyla eşleşir. Artifact kimliği
deney, seçim, veri hash'i, kapsam, hedef ve birimi içerir. Worker'ın
checksum yolunda v2 decoder hazır. Sentetik round-trip testi tahmin
eşitliğini, başka veri kümesi ve başarısız bias kapısının reddini
doğruladı. V2 üretim kayıt defterine alınmadı.

GBP aramasında [ONS perakende satışları](https://www.ons.gov.uk/businessindustryandtrade/retailindustry/datasets/poundsdatatotalretailsales)
sektör toplamı, [Nasdaq UK Merchant Sales](https://data.nasdaq.com/databases/UKMS)
premium erişim gerektirir ve ürün boyutu doğrulanmadı. Bu kaynakların
hiçbiri izinli ürün/GBP test girdisi olarak kabul edilmedi.

Ürün/GBP plan hazırlığı:
`python -m app.prepare_experiment_v2 CSV PROFILE TEMPLATES SEEN OUTPUT --mode fixed_origin --source-id ID --attestation EVIDENCE`.
Son 12 tam ay test, önceki 12 ay doğrulama, daha eski ardışık tam
aylar eğitim olur. Kohort için yalnız eğitim kesimine kadar olan ciro
değerleri okunur. CSV'nin tamamının hash'i doğrulanır.
Kaynak kimliği ve görülmemiş dönem kanıtı veri sağlayandan gelir.

Test açılmadan önce aynı kaynak kimliğinin tarih aralığı ortak yerel
deftere kaydedilir. Başka koşu dizini veya deney modu aynı veya örtüşen
ayları tekrar açamaz. Varsayılan defter repo kökündeki
`artifacts/evaluations/v2/.test-ledger` dizinidir. Aynı kaynak için
tek defter tutulmalı ve defter yedeklenmelidir. Gerçek ürün/GBP testinin
açılması için uygun veri ve görülmemiş dönem kaydı hâlâ gerekli.

Kabul edilmiş v2 testten sonra yerel model paketi hazırlanabilir:
`python -m app.refit_experiment_v2 PLAN SEEN CSV PROFILE RUN OUTPUT`.
Komut seçim mührünü, test talep makbuzunu ve test raporunun hash'ini
doğrular. Sadece mühürlü kohort yeniden eğitilir. Manifestte her
model dosyasının SHA-256 değeri vardır. Paket yeni dizine yazılır
ve üretim kaydı oluşturmaz. Sentetik test, sonradan gelen ürünün
dışarıda kaldığını ve worker okuyucusunun tahmini tekrar ürettiğini
doğruladı. Gerçek ürün/GBP test sonucu bekleniyor.
