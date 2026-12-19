# Sales Forecasting

[Sunumda kod bul](KOD_REHBERI.md) · [Jüri provası](docs/SUNUM_HIZLI_ERISIM.md) · [Mimari](docs/MIMARI.md) · [Veri akışı](docs/VERI_AKISI.md) · [Modeller](docs/MODELLER.md) · [API](docs/API_REHBERI.md) · [Veritabanı](docs/VERITABANI.md) · [Doğrulama raporu](REFACTORING_RAPORU.md)

React arayüzü satışları şirket, ülke, müşteri ve ürün düzeyinde inceler. FastAPI ve worker hizmetleri eğitimle tahmini yürütür. İlk açılışta örnek hesabı seçin veya kayıt olun. Sentetik veri sayfasında bir senaryo seçip adet ve ciro grafiklerini inceleyebilirsiniz. Kaydetme işlemleri için PostgreSQL gerekir.


Yapay zekâ tabanlı çok seviyeli satış tahmin sistemi.

## AutoML ile 12 aylık tahmin

Docker Desktop açıkken Windows'ta [baslat.bat](baslat.bat) çalıştırın.
Kurulum yerel adresi gösterir. Varsayılan adres http://127.0.0.1:5173.
**Demoyla başla → AutoML ile karşılaştır → Tahmini hazırla** yolunu izleyin.
Model değerlendirmesini ve kaydedilen 12 aylık tahmini ayrı ayrı açabilirsiniz.
Klasik eğitim ve F09 seçimleri korunur. Birden fazla dönemi görmek için
**Uzun demoyu aç** seçeneğini kullanın. Bu 96 aylık sentetik örnek,
otomatik modda beş doğrulama yılı ve ayrı bir son yıl kontrolü sağlar.

Yirmi adaydan seriye uygun olanlar aynı aylarda sınanır. Genel model
başarısı veri setine göre değişir. Kısa demoda tek doğrulama başlangıcı
olduğundan yeni yönteme otomatik terfi verilmez.

- [Kullanım kılavuzu](docs/USER_GUIDE.md) ve [tekrarlanabilir kurulum](docs/REPRODUCIBILITY.md)
- [Mimari](docs/AUTOML_ARCHITECTURE.md), [modeller ve deney envanteri](docs/AUTOML_MODEL_REGISTRY.md)
- [Seçim politikası](docs/AUTOML_SELECTION_POLICY.md) ve [doğrulama raporu](docs/AUTOML_VALIDATION_REPORT.md)
- [Model kaydı, sürüm dönüşü ve izleme](docs/MODEL_DEPLOYMENT.md)

## Mevcut aşama

React arayüzü, PostgreSQL, API ve worker ile dört kapsamda kayıtlı
12 aylık tahmin üretilebiliyor. Paketleme ve demo çalışmaları
[F12 doğrulama kaydında](docs/evidence/F12.md) izleniyor.

## Klasörler

- backend/: FastAPI ve worker giriş noktalarını içeren ortak Python paketi.
- frontend/: React + TypeScript arayüzü.
- docs/contracts/: canonical veri, API, enum ve deney sözleşmeleri.
- docs/decisions/: K01–K12 kararları ve açık teyitler.
- docs/evidence/: doğrulama kayıtları.
- data/fixtures/: küçük, tamamen sentetik örnekler.
- scripts/: bağımlılıksız sözleşme kontrolü.
- docs/GELISTIRME_YOL_HARITASI.md: kaynak planın bu depodaki takip kopyası.
- docs/STATUS.md: bu çalışma oturumunun durumu.

## Yerel servisler (Windows PowerShell)

Docker Desktop'ta Linux motorunu başlat. Depo kökünde ilk kurulumda `.env.example` dosyasını
`.env` olarak kopyala ve `POSTGRES_PASSWORD` değerini yerel bir parolayla değiştir.

```powershell
docker compose up --build -d --wait
docker compose ps
docker compose logs --tail 50 api worker db
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health/ready
```

Arayüz için ayrı bir terminalde `frontend` klasöründe `npm ci` ve `npm run dev` çalıştır.
Geliştirme adresi varsayılan olarak `http://localhost:5173`. Üretim derlemesi için
`npm run build` kullan. Worker eğitim ve tahmin kuyruğunu işler.
`docker compose down` servisleri durdurur, veritabanı ve model
volume'larını korur.

Önceden hazırlanmış imajlarla çalışma, demo yedeği ve sunum sırası için
[yerel demo kılavuzuna](docs/DEMO.md) bak.

Uygulama istek logları JSON olarak yazılır. `X-Request-ID` yanıt başlığındaki
kimlikle API logundaki `request_id` alanı eşleştirilebilir. Log seviyesini
`LOG_LEVEL` ile ayarlayabilirsin.

## Ayrı PostgreSQL test ortamı

```powershell
docker compose -f compose.test.yaml up -d --wait
docker compose -f compose.test.yaml exec db psql -U sales_forecasting_test -d sales_forecasting_test -c "SELECT current_database();"
docker compose -f compose.test.yaml down
```

Yerel entegrasyon testleri için bağlantı `127.0.0.1:55432`, veritabanı ve kullanıcı
`sales_forecasting_test`, parola `local-test-only`. Gerekirse host portunu
`TEST_DB_PORT` ile değiştir. Test verisi bellekte tutulur ve DB durdurulduğunda silinir.

## Tüm proje kontrolleri

Proje kökünde PowerShell 7, uv ve Node.js 24 ile `./scripts/check.ps1` çalıştır.
Bu komut backend lint, biçim ve testleri, sözleşme testleri ve TypeScript kontrolüyle
frontend üretim derlemesini çalıştırır. GitHub Actions aynı komutu çağırır.

## İlk kontrol (Windows PowerShell)

Node.js kurulu bir ortamda, bu klasörde:

```powershell
node --test scripts/contracts.test.mjs
git status --short
```

Bu testler yalnızca F00 sözleşmelerini doğrular; DB atomikliği veya T01–T12 uygulama kabulünün yerine geçmez.
## Backend geliştirme ortamı (F01.02)

Ön koşul: `uv` komutu PATH üzerinde bulunmalı. Doğrulanan ortam: uv 0.11.7 ve Python 3.12.13.
Python 3.12 seçimi `backend/.python-version`, desteklenen aralık `backend/pyproject.toml` içinde tanımlıdır.
`uv`, eksik Python sürümünü indirebilir. İlk kurulum ağ erişimi gerektirir.

Proje kökünde PowerShell ile tüm backend kontrolleri:

```powershell
./scripts/check-backend.ps1
```

Betik veri ve tahmin bağımlılıklarını kurar, Ruff ile kodu ve biçimi denetler.
Pytest aşamasına açık sipariş testleri için pandas 3.1.1 eklenir.
PostgreSQL testleri için [test kurulumunu](docs/REPRODUCIBILITY.md) izleyin.
Bağımlılık çözümü `backend/uv.lock` ile takip edilir. Sanal ortam Git'e eklenmez.

Tek tek çalıştırmak veya biçimlendirmeyi uygulamak için:

```powershell
cd backend
uv sync --locked --extra data --extra forecasting
uv run --locked --no-sync ruff check .
uv run --locked --no-sync ruff format .
uv run --locked --no-sync --with pandas==3.1.1 python -m pytest
```

Bu aşamada kurulum testi ortak Python paketinin ortamdan import edilebildiğini kontrol eder; iş mantığı ve servis testleri ilgili geliştirmelerle eklenecek.
Node/PostgreSQL ve uygulama bağımlılıklarının uyumu ilgili F01 işlerinde doğrulanacak.

## Veri ve atıf

Fixture dosyaları ekip için oluşturulmuş sentetik örneklerdir; UCI verisi veya gerçek model başarısı değildir.
### Online Retail II verisini hazırlama

UCI Online Retail II veri kümesi CC BY 4.0 lisanslıdır. Atıf için Chen, D. (2012),
*Online Retail II*, UCI Machine Learning Repository, DOI 10.24432/C5CG6D.
[UCI veri kümesi ve lisans](https://archive.ics.uci.edu/dataset/502/online+retail+ii)

Proje kökünde PowerShell 7 ile:

```powershell
$url = 'https://archive.ics.uci.edu/static/public/502/online%2Bretail%2Bii.zip'
curl.exe --fail --location $url --output data/raw/online_retail_II.zip.part
if ($LASTEXITCODE -ne 0) { throw 'UCI indirme hatası.' }
$downloadedAt = [DateTimeOffset]::UtcNow.ToString('o')
Move-Item data/raw/online_retail_II.zip.part data/raw/online_retail_II.zip -Force
Expand-Archive data/raw/online_retail_II.zip data/raw -Force
$workbook = 'data/raw/online_retail_II.xlsx'
@{
    url = $url
    citation = 'Chen, D. (2012). Online Retail II. UCI Machine Learning Repository. doi:10.24432/C5CG6D'
    license = 'CC BY 4.0'
    downloaded_at_utc = $downloadedAt
    archive_sha256 = (Get-FileHash data/raw/online_retail_II.zip -Algorithm SHA256).Hash.ToLowerInvariant()
    raw_sha256 = (Get-FileHash $workbook -Algorithm SHA256).Hash.ToLowerInvariant()
} | ConvertTo-Json | Set-Content data/raw/online_retail_II.source.json -Encoding utf8

$profile = uv run --project backend --locked --extra data python -m app.retail_workbook $workbook data/canonical/online_retail_II.csv --verify-uci-coverage --verify-repeatability
if ($LASTEXITCODE -ne 0) { throw 'Canonical CSV hazırlama hatası.' }
$profile | Set-Content data/canonical/online_retail_II.profile.json -Encoding utf8
```

Profilde sayfa başına kolonlar, ham satır sayısı, tarih aralığı, aylık sayımlar, eksik
alan sayıları, dışlanan satırlar, ay kapsamı, sayfaların tarih kesişimi ve iki koşunun canonical SHA-256 sonuçları bulunur.
Birden fazla koşula uyan satırlarda öncelik iptal, pozitif olmayan miktar ve
pozitif olmayan fiyat sırasındadır. Hatalı tarih, eksik ürün kodu veya dört
ondalık basamağı aşan fiyat hazırlamayı durdurur. Hata mesajı kaynak sayfayı ve
satırı içerir. Üretilen dosyalar Git tarafından yok sayılan veri dizinlerinde tutulur.
Ham veri, modeller ve DB yedekleri Git'e eklenmez. Gerçek müşteri kimlikleri test fixture'larına veya loglara kopyalanmaz.

## GitHub

Depo sınırı bu klasördür; üst klasördeki analiz belgeleri taşınmaz.
Uzak depo: https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application
`origin` bu adrese bağlıdır. Uzak depodaki ilk yol haritası commit'i ve kök `GELISTIRME_YOL_HARITASI.md` dosyası birleştirilerek korundu.

## PostgreSQL migration

Migration komutu sürümleri sırayla uygular ve başarılı sürümleri
`schema_migration` tablosuna kaydeder. Compose, API ve worker
başlamadan önce `migrate` servisini çalıştırır. Çıktıyı
`docker compose logs migrate` ile görebilirsin.
Yerel Python ile çalışırken backend dizininde API ve worker'dan önce
`python -m app.migrate` çalıştır. Komut `PGHOST`, `PGPORT`, `POSTGRES_DB`,
`POSTGRES_USER` ve `POSTGRES_PASSWORD` değerlerini okur.

Geçici test PostgreSQL üzerinde boş kurulum, önceki şemadan yükseltme ve
kısıtları doğrulamak için proje kökünde aşağıdaki komutları çalıştır.

```powershell
docker compose -f compose.test.yaml up -d --wait
$env:TEST_DATABASE_URL = 'postgresql://sales_forecasting_test:local-test-only@127.0.0.1:55432/sales_forecasting_test'
uv run --project backend --locked python -m pytest backend/tests/test_migrations.py
Remove-Item Env:TEST_DATABASE_URL
docker compose -f compose.test.yaml down
```

`TEST_DB_PORT` ile farklı port seçildiğinde bağlantı adresindeki portu da güncelle.

## CSV aktarımı

Compose başlangıcı tamamlandığında proje kökündeki sentetik örnekle
multipart aktarımı dene.

```powershell
curl.exe -sS -X POST http://localhost:8000/api/v1/datasets/import -F 'file=@data/fixtures/valid_small.csv;type=text/csv' -F 'metadata=<data/fixtures/valid_small.metadata.json'
```

Başarı yanıtındaki `id` ile `GET /api/v1/imports/{id}` üzerinden aktarım özetini
sorgula. 422, 409 veya kayda alınabilen 503 yanıtında özet `error.details`
içindedir. `valid_count` doğrulanan satırları, `committed_count` veritabanına
yazılan satırları sayar. Hata listesinde ilk 250 bulgu gösterilir.
Dosya sınırı 128 MiB'dir. CSV başlığının altında en az bir satış bulunmalıdır.
İsteğe bağlı `Idempotency-Key` başlığı 1–128 karakter kabul eder
(`A–Z`, `a–z`, `0–9`, `.`, `_`, `:`, `-`). Aynı anahtar farklı bir
geçerli CSV veya metadata ile kullanılırsa `409 IdempotencyConflict`
döner. Aynı içerik tekrarında `409 DuplicateImport` mevcut dataset'i gösterir.

## Aylık satış ve uygunluk

`GET /api/v1/datasets/{id}/sales?start=2009-12-01&end=2012-01-01` şirket
cirosunu ay ve kapsam etiketiyle döndürür. `target=quantity` miktarı seçer.
Ülke, ürün veya müşteri için `scope` ve `entity_id` parametrelerini kullan.
Ülke veya müşteri geçmişinde `unknown=true` eksik kimlik grubunu gösterir.

`GET /api/v1/datasets/{id}/eligibility?cutoff=2010-11-01`, Kasım 2010 dahil
şirket serisinin uygunluğunu ölçer. Eşikler ilk gözlemden sonra en az 12
tam kapsanan ay ve bunların en az 6'sında pozitif satıştır.

## Aylık analiz raporu

Kaynak CSV ve profilini ürettikten sonra proje kökünde çalıştır.

```powershell
uv run --project backend --locked --extra analysis python -m app.monthly_analysis data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json artifacts/evaluations/f04
```

Komut JSON ve PNG üretir. Betimsel istatistikler tüm tarihsel pencereyi,
uygun seri ve feature sayımı geliştirme cutoff'una kadar olan kayıtları kullanır.
[Gerçek veri raporu](docs/evidence/F04.md)

## Baseline deneyleri

Şirket cirosunda naive ve seasonal naive modellerini aynı altı validation
ayında karşılaştırmak için proje kökünde çalıştır.

```powershell
uv run --project backend --locked python -m app.baseline_experiment validation data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json artifacts/evaluations/baseline-validation.json
```

Rapor gözlem, tahmin, origin, ufuk ve bölüm bilgilerini içerir. Satır
tutarları GBP'nin 1/10.000 biriminde tamsayıdır. MAE ve RMSE GBP olarak
raporlanır. `test` ve `demo-refit` aşamaları ayrı çalışır ve açık
`--algorithm` seçimi ister. Bağımsız gerçek veri testi F09 aşamasına
bırakılmıştır. [Validation sonuçları](docs/evidence/F05.md)

## Kalıcı eğitim ve tahmin işleri

`docker compose up --build -d --wait` şemayı kurar, API sağlığını bekler
ve tek worker başlatır.
Model dosyaları `model_artifacts` volume'unda saklanır. Worker iş lease'ini
15 saniyede bir uzatır ve 60 saniye boyunca yenilenmeyen işi Failed olarak
işaretler.

### Compose yedeği ve geri yükleme

Eğitim ve tahmin işlerinin bitmesini bekle. API ve worker'ı durdur,
PostgreSQL'i çalışır bırak. Yedek dizinini depo dışında veya yok sayılan
bir dizinde oluştur. Komut, mevcut bir yedek dizininin üzerine yazmaz.

```powershell
docker compose stop api worker
python scripts/compose-snapshot.py --project sales-forecasting backup ../sales-demo-snapshot
docker compose up -d --wait
```

Yedek, PostgreSQL dump dosyası, model arşivi ve ikisinin SHA-256
değerlerini içeren manifestten oluşur. Geri yüklemeyi yeni bir Compose
projesinde yap. Yükleme tamamlanana kadar API ve worker'ı başlatma.
Kaynak API aynı anda açıksa hedef proje için farklı bir localhost portu
kullan.

```powershell
$env:API_PORT = '18084'
docker compose -p sales-forecasting-restore up -d --wait db
python scripts/compose-snapshot.py --project sales-forecasting-restore restore ../sales-demo-snapshot
docker compose -p sales-forecasting-restore up -d --wait
Remove-Item Env:API_PORT
```

Geri yükleme boş bir veritabanı ve boş bir model volume'u gerektirir.
Başarısız geri yüklemede kaynak proje ve yedek dosyaları korunur. Yüklemeyi
yeniden denemek için yeni bir boş hedef proje kullan. Normal yeniden
başlatma için `docker compose down` ve `docker compose up -d --wait`
komutları kullanılabilir. `down --volumes` kalıcı veriyi siler.

### Eğitim ve tahmin API akışı

`POST /api/v1/training-runs` için `dataset_id`, `scope=company`,
`target=revenue` ve `experiment_version=1` gönder. `GET` ile işin
Completed olmasını ve model kimliğini bekle. Tahmin için
`POST /api/v1/forecast-runs` isteğinde aynı dataset/scope/target,
`model_id` ve Aralık ayı başlangıcı olan `fiscal_start` gönder.
Yanıttaki kimlikle kaydedilen tahmin `GET /api/v1/forecast-runs/{id}`
üzerinden açılır.

## Arayüzden şirket tahmini

API ve worker çalışırken `npm --prefix frontend run dev` ile arayüzü aç.
Veri Yükleme ekranında `data/fixtures/company_demo.csv` ve
`data/fixtures/company_demo.metadata.json` dosyalarını seç. Yüklemeden
sonra geçmişi aç, baseline eğitimini başlat ve mali yıl başlangıcı olarak
örneğin 1 Aralık 2011'i seç. Kaydedilen tahminde URL yeniden kullanılabilir. Eğitim ekranında ülke, ürün veya müşteri kapsamı ve bilinen bir kimlik seçilebilir. Tahmin geçmişi dataset, kapsam ve hedefe göre filtrelenebilir.

Vite `/api` çağrılarını varsayılan olarak `http://127.0.0.1:8000`
adresine yönlendirir. Farklı API portu için `API_PROXY_TARGET`
değeriyle Vite'ı yeniden başlat.

Tarayıcı testini çalışır API, worker ve yalnız testte kullanılan bir
veritabanıyla `npm --prefix frontend run test:e2e` komutuyla başlat.
Varsayılan arayüz `http://127.0.0.1:5173`. Farklı adres
`PLAYWRIGHT_BASE_URL` ile verilebilir. Chrome kuruluysa
`PLAYWRIGHT_CHANNEL=chrome` kullanılabilir. Chromium kurulumu için
`frontend` dizininde `npx playwright install chromium` çalıştır.

## Pooled ciro feature tabloları

```powershell
uv run --project backend --locked python -m app.pooled_features data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json artifacts/evaluations/f09
```

Komut, Kasım 2010 dahil ülke, ürün ve müşteri için ayrı feature CSV ve
kohort manifestleri üretir. Gerçek kimlik içerebilen manifestler yerel
artifact dizinindedir. Aynı dizine tekrar çalıştırıldığında aynı baytlar
kabul edilir. Yeni veri veya konfigürasyon için yeni çıktı dizini kullan.

## XGBoost karşılaştırması ve bağımsız test

Validation dört XGBoost adayını naive ve seasonal naive ile aynı
entity-ay çiftlerinde karşılaştırır. Seçim ve validation dosyasının
SHA-256 değeri `selection.json` içine yazılır. Test aşaması aynı kaynak,
özellik kodu ve kilitli konfigürasyon ile çalışır.

```powershell
uv run --project backend --locked --extra forecasting python -m app.pooled_experiment validation data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json artifacts/evaluations/f09-experiment
uv run --project backend --locked --extra forecasting python -m app.pooled_experiment test data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json artifacts/evaluations/f09-experiment
```

Tahmin satırları gerçek kimlik içerebildiği için raporlar yerel, Git'in
yok saydığı artifact dizinine yazılır. Test sonucu aynı dizinde bir kez
kaydedilir.

## Sonraki iş

Yeni geliştirmeleri [Tahmin Doğruluğu Yol Haritası](docs/TAHMIN_DOGRULUGU_YOL_HARITASI.md)
üzerinden takip et. İlk adım D00 başlangıç ve deney envanteri; ardından
deney v2, bağımsız veri ve ortak backtest çalışmalarıdır.
Ekip üyesiyle temiz kurulum ve canlı demo provası kayıtları da yeni planın D09 aşamasında izlenir.
[Teslim belgeleri](docs/delivery/README.md) · [Demo kılavuzu](docs/DEMO.md)
Resmi teslim tarihi ve onaylı RAD sürümü için ekip teyidi açık; geçici çalışma hedefi yol haritasındaki Ocak 2027 tarihleridir.
