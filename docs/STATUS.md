# Geliştirme durumu — 8 Aralık 2026

## 8 Aralık 2026 test sonuçları

- **PostgreSQL 16** — Yalıtılmış `sales_forecasting_test` veritabanıyla 127 backend testinin tamamı geçti (6,01 sn). Bunların 23'ü veritabanı bağlantısı gerektiriyor. FastAPI test istemcisi, `httpx` kullanımı için bir kullanımdan kaldırma uyarısı verdi.
- **Chrome ve Playwright** — 10 tarayıcı testinin tamamı geçti (29,9 sn). UC-01–UC-11 akışı ve ay sonu ciro güncellemesi yerel API ile doğrulandı. Paket ayrıca klavye gezinmesini, dar ekran düzenini, kontrollü API yanıtlarıyla tahmin büyümesi hesaplarını ve durum sorgulamasını kapsıyor.

## İlk oturum: F00 + F01.01

- F00.01: K01–K12 karar kaydı oluşturuldu; ekip incelemesi açık.
- F00.02: Resmi teslim tarihi teyidi bekleniyor; tamamlanmadı.
- F00.03–07: Veri, enum, deney ve API sözleşmeleri yazıldı. Ekip incelemesi bekleniyor.
- F00.08: FR/UC → iş → test → kanıt matrisi oluşturuldu.
- F00.09: Geçerli ve hatalı sentetik CSV hazır; sözleşme kontrolleri geçti.
- F00.10: Kaynak/fixture erişim ve atıf ayrımı README'de yazıldı.
- F01.01: Ayrı sales-forecasting klasörü ve main dalında yerel Git deposu hazır.

F00 aşamasının tamamı kapatılmadı: resmi tarih/RAD sürümü ve ekip kabulü açık.
Kaynak yol haritasındaki tamamlanma kutuları ekip incelemesi yapılmadan işaretlenmedi.
Bu depodaki docs/GELISTIRME_YOL_HARITASI.md takip kopyasıdır; üst klasördeki kaynak korundu.

F01.02: Python 3.12.13 ortamı, kurulabilir backend paketi, uv.lock ve lint/format/test komutları eklendi.
Kontroller başarılı: Ruff lint/format ve 1 Pytest testi. [F01.02 kanıtı](evidence/F01.02.md).
WindowsApps Python alias'ı yerine uv tarafından yönetilen Python kullanılıyor.
F01.03: React + TypeScript iskeleti, sayfa rotaları ve npm kilit dosyası eklendi.
`frontend` klasöründe `npm ci` ile kurulum, `npm run dev` ile yerel çalıştırma yapılır.
`npm run build` TypeScript kontrolünü ve üretim derlemesini tamamladı.

F01.04: Yerel geliştirme için `.env.example` eklendi. Gerçek değerler Git'in yok saydığı
`.env` dosyasına yazılır.

F01.05, F01.06 ve F01.08: PostgreSQL, API ve worker Docker Compose ile çalıştırıldı.
API ve worker aynı imaj kimliğini kullandı. Worker iş yürütmeden bekledi.
PostgreSQL durdurulduğunda liveness 200 ve readiness 503 döndü. PostgreSQL yeniden
başlatılınca readiness 200 döndü. Frontend üretim derlemesi ve altı rota için HTTP önizlemesi geçti.

F01.07: API hata gövdesi, doğrulanan istek kimliği, JSON log ve ortak yapılandırma eklendi.
Docker üzerinden 200/404 yanıtları, istek kimliği ve API/worker logları doğrulandı.
F01.09: Ayrı ve geçici PostgreSQL servisi doğrulandı.
F01.10–11: Ortak kontrol komutu yerelde geçti ve Windows çalıştırma adımları README'ye eklendi.
GitHub Actions akışı depoya eklendi. Uzak koşu ve ikinci ekip üyesinin temiz kurulum kabulü bekliyor.
GitHub origin: https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application
Mevcut uzak main geçmişi yerel hazırlık commit'leriyle birleştirildi; kökteki yol haritası korundu.

Kanıt: [F00 kontrolleri](evidence/F00.md).

## F02 veri hazırlama

- F02.03–11 ve F02.14: Excel adapter'ı ve sentetik testler eklendi. Kolon eşlemeleri,
  fiziksel kaynak satırı, tekil dışlama nedenleri, eksik boyutlar, hassasiyet ve
  satır dengesi test edildi. Hazırlama hatasında önceki CSV korunuyor.
- F02.02 ve F02.12–13: Tam çalışma kitabında sayfa profili ve ay kapsamı
  doğrulandı. İki koşu aynı SHA-256 değerini verdi. Canonical doğrulayıcı
  1.041.670 kaydı kabul etti. [F02 kanıtı](evidence/F02.md)
- F02.01: Resmî UCI arşivi indirildi, çalışma kitabı hash eşleşmesi doğrulandı ve kaynak manifesti yazıldı.

## F03 PostgreSQL şeması

- F03.01–04 ve F03.13 için iki migration eklendi. Dataset snapshot güncellemesi
  reddediliyor ve satışlar dataset/sayfa/fiziksel satır anahtarıyla ayırt ediliyor.
- Geçici PostgreSQL 16 üzerinde boş kurulum, tekrar çalıştırma, önceki sürümden
  veri koruyan yükseltme ve temel kısıtlar test edildi.
- F03.05–09, F03.11–12 ve F03.14: Multipart doğrulama, atomik snapshot
  kaydı, sorgulanabilir hata özeti ve T01/T02 senaryoları tamamlandı.
  Tam UCI canonical dosyası ile 1.041.670 satışın yazıldığı doğrulandı.
  [Aktarım doğrulaması](evidence/F03.md)
- F03.10: Aynı CSV hash tekrarı ve istemci idempotency anahtarının farklı içerikle kullanımı 409 ile sonuçlanır. Eşzamanlı istekler ve rollback sonrası tekrar doğrulandı.

## F04 aylık satış ve uygunluk

- F04.01–08 ve F04.12 tamamlandı. Dört satış kapsamı, ciro ve miktar
  hedefleri, kaynak takvim ayı, sıfır ay, eksik kimlik alt toplamı ve
  cutoff bazlı uygunluk PostgreSQL ve API üzerinden doğrulandı.
- F04.09 ve F04.13 tamamlandı. Kısmi ay geçmişte etiketleniyor. Model eğitim ve skor girdileri yalnızca tam aylardan hazırlanıyor. Betimsel rapor model seçimine girdi vermiyor.
- F04.10–11 tamamlandı. Aylık grafik, hareketli ortalama, seri uzunluğu ve sıfır oranı raporlandı. Ülke, ürün ve müşteri geliştirme cutoff'unda pooled model asgari eşiklerini geçti.
  [F04 doğrulaması](evidence/F04.md)

## F05 baseline deneyleri

- Şirket cirosu için naive ve seasonal naive, yeniden yüklenebilir
  model dosyaları, recursive ufuk ve koşullu MAPE eklendi.
- Gerçek UCI validation penceresinde seasonal naive seçildi. Bağımsız
  test aşaması sentetik veriyle doğrulandı. Gerçek test sonucu üretilmedi.
  [Deney doğrulaması](evidence/F05.md)

## F06 kalıcı işler

- F06.04–05 ve F06.10 için PostgreSQL iş alma, deneme sahipliği ve
  atomik tahmin kaydı eklendi. Eşzamanlı iki bağlantıdan biri işi aldı.
- Süresi dolan lease yeniden uzatılamıyor ve eski attempt yazamıyor.
  Kurtarma işlemi süresi dolan çalışmayı `Failed` olarak işaretliyor.
- Tahmin noktaları tam 12 aylık mali dönemle eşleştiğinde
  `Completed` ve tüm noktalar aynı transaction'da yazılıyor.
- F06 tamamlandı. Şirket cirosu için eğitim ve tahmin API uçları worker'a bağlandı. Validation değerlendirmesi, final refit, artifact yayını, checksum ve çökme kurtarması doğrulandı. [F06 doğrulaması](evidence/F06.md)

## F07 ilk şirket tahmini

F07.01–09 tamamlandı. Kullanıcı CSV ve metadata yükleyip PostgreSQL
geçmişini açabiliyor, baseline eğitimi başlatabiliyor ve kaydedilen 12 mali
ayı grafik ve tabloda görebiliyor. Chrome uçtan uca testi hata yollarını
ve sayfa yenilemeyi doğruladı. API ve worker yeniden başlatıldığında
tahmin sonucu aynı kaldı ve yeni eğitim işi yaratılmadı.
[F07 doğrulaması](evidence/F07.md)

## F08 dört seviyeli tahmin

F08 tamamlandı. Şirket, ülke, ürün ve müşteri cirosu için baseline eğitim
ve tahmin uçları çalışıyor. İsimli kapsamlar bilinen ve geliştirme
cutoff'unda uygun entity istiyor. Model eşleşmesi API ve worker'da
doğrulanıyor. Arayüzde kapsam seçimi ve filtrelenebilir tahmin geçmişi
açıldı. Gerçek UCI verisinde dört kapsam da 12 mali ay üretti.
[Doğrulama](evidence/F08.md)

## F09 pooled feature hazırlığı

F09.01–05 tamamlandı. Kasım 2010 cutoff'unda ülke, ürün ve müşteri
kapsamlarının ciro kohortları ve feature tabloları ayrı üretildi.
Entity kodları yalnız fit satırlarından öğrenildi. Kanonik veri ve feature
SHA-256 değerleri sabit manifestlere kaydedildi. F09.06–11 tamamlandı. Dört XGBoost adayı validation ile karşılaştırıldı ve üç kapsamda seasonal naive seçimi bağımsız testten önce kilitlendi. [Feature doğrulaması](evidence/F09.md)

F09.12–13 ve F09.15–16 tamamlandı. Haziran–Kasım 2011 bağımsız testinde
kilitli seasonal naive yöntemleri değerlendirildi. Validation tekrarında
çıktılar birebir eşleşti. F09.14 kapsamında worker, eşleşen kanonik veri
ve deney ayarları için kilitli yöntemi 24 tam ayla yeniden eğitip demo
ModelVersion kaydını yayınlıyor. Üç kapsam PostgreSQL üzerinde sentetik
fixture ile doğrulandı. İleri model fizibilitesi için üç kapsam da
asgari veri eşiklerini geçtiği için F09.17 koşulu oluşmadı.

## F10 React arayüzü

F10.05 tamamlandı. Satış geçmişi tarih aralığı, kapsam, entity ve hedef
filtrelerini API'ye gönderiyor. Filtre değişiminde önceki istek iptal
ediliyor. Kullanıcının seçtiği bitiş ayı aralığa dahil. Tahmin formu
veri kümesi, kapsam veya entity değiştiğinde seçili model kimliğini
temizliyor. Chrome testi gerçek API, worker ve PostgreSQL ile ürün
miktarı filtresini ve model kimliğinin sıfırlanmasını doğruladı.

F10.06 kapsamında eğitim formu deney dönemlerini `GET /api/v1/experiments/1`
üzerinden okuyor. Otomatik baseline seçimi kullanılabilir. SARIMA ve
XGBoost seçenekleri gerekçeleriyle birlikte devre dışı.

F10.07 için mevcut durum sorgulama davranışına Chrome regresyon testleri
eklendi. Eğitim tamamlandığında, tahmin başarısız olduğunda ve çalışan
eğitimin detay sayfasından ayrılınca yeni sorgu gönderilmediği doğrulandı.

F10.08 kapsamında tamamlanan eğitimin model bağlantısı değerlendirme
sayfasını açıyor. API, model serisinin kayıtlı metriklerini ve eşleşen
F09 modelinde kapsam kohortunun doğrulama ve bağımsız test özetlerini
döndürüyor. Ekranda MAE, RMSE, MAPE gerekçesi ve yöntem seçimi gösteriliyor.

F10.09 kapsamında Tahmin Gezgini dört kapsamı ve entity aramasını
ortak seri alanlarıyla sunuyor. Ciro (GBP) kullanılabilir hedef; miktar
seçeneği model desteği olmadığı için devre dışı. Mali yıl alanı seçili
modelin eğitim bitişinden sonraki ilk 1 Aralık yılını öneriyor.

F10.10–11 tamamlandı. Tahmin detayında gerçekleşen ciro ve tahmin farklı
çizgi stilleriyle ortak GBP ekseninde gösteriliyor. Grafik ve tablo aynı
aylık satırları kullanıyor. Başlangıç çizgisi ve kısmi ay işareti var.
12 aylık toplam kayıtlı tahmin noktalarından hesaplanıyor.

F10.12 kapsamında tahmini büyüme, önceki mali yılın 12 tam ayındaki
ciro toplamına göre hesaplanıyor. Eksik veya kısmi ay ve sıfır geçmiş
cirosu durumlarında ekranda yüzde yerine gerekçe gösteriliyor.

F10.04 ve F10.13–16 kapsamında CSV doğrulama hatasında dosyanın tamamının
reddedildiği gösteriliyor. Kayıtlı Tahminler sayfası veri kümesi, kapsam
ve hedef filtrelerini kullanıyor ve her satır kalıcı çalışma URL'sine
bağlanıyor. Veri kümesi değiştiğinde entity, model ve mali yıl
seçimleri temizleniyor. Ana içeriğe klavye kısayolu ve dar ekranda
kaydırılabilir tablolar eklendi. Canlı akışta model kimlikleri, mali
yıl önerisi ve başarı durumu API kayıtlarından geliyor.

F10.02–03 kapsamında ortak API istemcisi ağ kesintilerini ve geçici
servis hatalarını normal istek hatalarından ayırıyor. Gönderilen sorgular
seçim veya sayfa değiştiğinde iptal ediliyor. Ekranlar yükleniyor, boş,
başarısız, kullanılamıyor ve tamamlandı durumları için ortak bildirim
bileşenlerini kullanıyor.

F10.01 kapsamında ortak üst alandaki aktif veri kümesi kimliği satış
geçmişine bağlanıyor. Yükleme ve çalışma başlatma işlemleri seçimi
güncelliyor. Menü geçmiş, eğitim, tahmin ve kayıtlı tahmin bağlantılarına
seçili veri kümesini taşıyor.

F10.17 ve F10 tamamlandı. UC-01–UC-11 yürüyüşü sentetik satış
verisiyle gerçek API, worker ve PostgreSQL üzerinde geçti. Dokuz
Chrome testi başarılı. [T09 yürüyüşü ve ekran görüntüleri](evidence/F10.md)

## F11 entegrasyon ve dayanıklılık

F11.02–04 ve F11.06–09 doğrulandı. Tam UCI aktarımı 33,771 sn sürdü
ve PostgreSQL sayımı 1.041.670 oldu. Eğitim Processing durumundayken
geçmiş ve kayıtlı tahmin okundu. 100 ölçülen kayıt okumasında p95
33,92 ms, 110 toplam istekte sıfır hata. Veri ve model değişiminden
sonra eski sonuç eşleşti. PostgreSQL kesintisi ve model dosyası
yokluğu doğrulandı. [Ölçümler ve test durumu](evidence/F11.md)

F11.05 ve F11.10 kapsamında kayıt okuma sorgu planları incelendi
ve sürüm kararı kaydedildi. Yerel testte 22 tamamlanmış tahminde
eksik nokta bulunmadı. F11.01 ile F11 tamamlandı.
[T01–T12 kanıt kaydı](evidence/test-register.json)

## F12 paketleme ve demo

F12.02–03 doğrulandı. API loopback üstünden erişiliyor. API ve worker
tek seferlik migration işi başarılı olduktan sonra başlıyor. Temiz
Compose projesinde ve tekrar başlatmada readiness geçti.
[Compose başlangıç kanıtı](evidence/F12.md)

F12.04–06 ve T12 doğrulandı. Volume'lar normal kapatma ve açmada
korundu. Eşleşen DB/model yedeği boş Compose projesine geri
yüklendi. Eski çalışma yanıtı ve aynı modelden yeniden üretilen
12 nokta ile model checksum'u eşleşti.

F12.01, F12.08 ve F12.10 tamamlandı. Varsayılan yerel Compose
kurulumu hazır imajlarla ve derlenmiş ön yüzle açıldı. Dokuz
Chrome testi geçti. Dört kapsam için hazır sentetik demo yedeği
üretildi ve ayrı boş projede doğrulandı. [Demo kılavuzu](DEMO.md)

F12.11 kapsamında `v0.1.0-rc.1` aday etiketi, kaynak commit'i,
bağımlılık kilitleri ve kanıt dizini ile eşleştirildi. F12.07 ve
F12.09 için ekip üyesiyle kurulum ve süre tutulan canlı prova açık.

## F13 teslim hazırlığı

Teknik rapor, poster ve sunum hazır. Kaynak, lock dosyaları,
migration'lar, testler, deney konfigürasyonu ve teslim belgeleri
arşivde kontrol edildi. F13.10 ekip prova soruları
[demo kılavuzunda](DEMO.md) yer alıyor. Ekip üyelerinin anlatım
doğrulaması ve kuruma teslim açık.
