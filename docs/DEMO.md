# Yerel demo

Varsayılan Compose yapılandırması demoda PostgreSQL, migration, API ve
worker'ı çalıştırır. API yalnız loopback üzerinde yayınlanır. PostgreSQL
ve worker için host portu açılmaz. Ön yüz de loopback üzerinde başlatılır.

## Önceden hazırlanacak dosyalar

İnternet bağlantısı varken Docker imajlarını hazırlayın ve ön yüzü
derleyin. Depo kökünde `.env.example` dosyasını `.env` olarak
kopyalayıp yerel bir PostgreSQL parolası belirleyin.

```powershell
docker compose pull db
docker compose build migrate
npm --prefix frontend ci
npm --prefix frontend run build
```

Aynı bilgisayarda Docker imajlarını, `frontend/node_modules` ve
`frontend/dist` dizinlerini saklayın. Chrome zaten kuruluysa
Playwright için `PLAYWRIGHT_CHANNEL=chrome` kullanılabilir.

## Yerel başlatma

```powershell
docker compose up --pull never --no-build -d --wait
docker compose ps -a
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health/ready
npm --prefix frontend run preview -- --host 127.0.0.1 --port 4173 --strictPort
```

Arayüz `http://127.0.0.1:4173` adresindedir. API portu değiştiyse ön
yüzü başlatmadan önce `API_PROXY_TARGET` değerini host API adresine
ayarlayın. Readiness kontrolünün `ready` döndüğünü, migration servisinin
0 ile çıktığını ve worker'ın çalıştığını kontrol edin.

## Hazır tahminlerle demo

UCI indirmesi veya tam eğitim için bekleme süresi varsa ayrı bir
demo projesinde sentetik bir snapshot hazırlayın. Çalışan API ve
ön yüze karşı gerçek tarayıcı yürüyüşü dört kapsamda eğitim ve 12
aylık kayıtlı tahminler oluşturur.

```powershell
$env:PLAYWRIGHT_BASE_URL = 'http://127.0.0.1:4173'
$env:PLAYWRIGHT_CHANNEL = 'chrome'
npm --prefix frontend run test:e2e -- --grep 'UC-01'
```

Koşu tamamlandığında [Compose yedekleme adımlarını](../README.md#compose-yedeği-ve-geri-yükleme)
uygulayın. Yedek manifestini dump ve model arşiviyle birlikte saklayın.
Yeni makinede imajlar yerelde hazırsa boş hedef projeyi `up --pull never
--no-build -d --wait db` ile başlatıp geri yükleyin. Ardından aynı
seçeneklerle tam projeyi açın. Kayıtlı Tahminler menüsündeki sonuçların
kimliği, eğitim kaydındaki deney sürümü ve tahmin provenance'ındaki
model SHA-256 değeri yedekten korunur. [Geri yükleme kanıtı](evidence/F12.md)

## 9 dakikalık sunum akışı

| Dakika | Gösterim |
| --- | --- |
| 0–1 | Yerel uygulamayı ve aktif veri kümesini aç. Sentetik girdiyi belirt. |
| 1–2 | Geçerli CSV ve metadata yükle. Bozuk tarihli CSV'nin ret ve satır hatasını göster. |
| 2–3 | Aylık şirket geçmişini, kısmi ayı ve ürün miktarı filtresini aç. |
| 3–4 | Eğitim dönemlerini ve model durumu geçişini göster. |
| 4–6 | Hazır şirket, ülke, ürün ve müşteri tahminlerini sırayla aç. |
| 6–7 | Geçmişi az müşteri seçildiğinde eğitim isteğinin reddini göster. |
| 7–8 | Gerçekleşen ve tahmini ciroyu, 12 aylık toplamı ve model değerlendirmesini aç. |
| 8–9 | Eski çalışma bağlantısına dön. Aynı tahminin tekrar açıldığını göster. |

## Demo sırasında hata

- Readiness 503 ise `docker compose ps -a` ve `docker compose logs db migrate api` ile servisi belirleyin. PostgreSQL hazır olduktan sonra `docker compose up --pull never --no-build -d --wait` çalıştırın.
- Eğitim ilerlemiyorsa `docker compose logs worker` çıktısında çalışma kimliğini arayın. Sunumu hazır tahmine geçerek sürdürebilirsiniz.
- Model dosyası kayıpsa eşleşen DB/model yedeğini yeni boş bir projede geri yükleyin. Başlamadan önce kaynak projenin portuyla çakışmadığını kontrol edin.
- Yerel imaj veya derlenmiş ön yüz eksikse bunları bağlantı varken hazırlayın. Demo günü yeniden indirme gerekmemesi için aynı bilgisayarda yukarıdaki başlangıcı önceden deneyin.

## API ile kayıt doğrulama

Kayıtlı Tahminler sayfasından bir çalışma kimliği seçin. Test
verisiyle aynı akışı uçtan uca çalıştırmak için
[yükleme ve eğitim örneklerini](../README.md#csv-aktarımı) kullanın.
Kayıtlı çalışmada dönen ayları ve provenance alanını karşılaştırın.

```powershell
$api = 'http://127.0.0.1:8000/api/v1'
$forecastId = Read-Host 'Kayıtlı tahmin kimliği'
$run = Invoke-RestMethod "$api/forecast-runs/$forecastId"
$run | Select-Object id, scope, target, fiscal_start, currency, returned_horizon, provenance
$run.points | Format-Table target_month, value
Invoke-RestMethod "$api/models/$($run.model_id)/evaluation"
```

[Gerçek ekran yürüyüşü](evidence/F10.md) yükleme, hata, geçmiş,
değerlendirme ve kayıtlı tahmin sayfalarını gösterir.

## Sürüm adayı doğrulaması

Depo kökünde `node scripts/check-release.mjs HEAD <yedek-dizini>`
çalıştırın. Komut çalışma ağacındaki değişiklikler yerine verilen Git
referansındaki dosyaları okur. Demo kaynak commit'ini, çalışma zamanı
dosyalarını, iki bağımlılık kilidini ve kanıt dizinini doğrular.
Yedek dizini verilirse dump ve model arşivini de commit'teki manifestle
karşılaştırır. Yerel Windows/PostgreSQL doğrulamasında çıktı
`validation_environment: native-windows-postgresql` ve
`compose_verified: false` alanlarını gösterir. Compose teslim kontrolü
için `node scripts/check-release.mjs --require-compose HEAD <yedek-dizini>`
çalıştırın. Önceki Compose etiketi kendi manifestini kullanır.

Aday etiketi `v0.1.0-rc.1`. Etiketi aynı komutun ilk
argümanı olarak doğrulayabilirsiniz. Canlı prova ve ekip üyesinin temiz
kurulum kaydı açık. Hazır yedeğin ait olduğu
deney ile yeni sürümün uygulama dosyaları ayrışırsa demo kanıtını
yeniden üretin.

## Ekip prova soruları

- Veri sorumlusu, fiziksel kaynak satırı kimliğini ve kısmi ayı gösterir. CSV reddinde transaction'ın geri alınmasını açıklar.
- Model sorumlusu, doğrulama seçimi ile bağımsız testi ve demo eğitimini ayrı dönemler üzerinde gösterir.
- Uygulama sorumlusu, çalışma kimliğinden API, PostgreSQL noktaları ve React grafiğine kadar sonucu izler. Eksik model dosyasında çalışma durumunu ve run ID logunu bulur.
- Her ekip üyesi aynı akışı baştan sona anlatır ve boş projeye yedek geri yükleme adımlarını tekrarlar.
