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
