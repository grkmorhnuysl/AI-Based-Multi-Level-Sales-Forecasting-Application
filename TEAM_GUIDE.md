# Ekip kurulum ve yeniden üretim kılavuzu

Varsayılan uygulama, Online Retail II işlemlerinden GBP ciro tahmini üretir. React, FastAPI, worker ve PostgreSQL ortak giriş noktalarıdır. İsteğe bağlı Iowa profili Class E toptan satış işlemlerini USD, Iowa ilçesi, SKU ve mağaza kimliğiyle işler. Etkinleştirme ve örnek kurulum [final teslim kılavuzundadır](final-delivery/INSTALLATION-GUIDE.md). Çevrimdışı araştırma mühürleri ve sonuçları önceki konumlarında korunur.

[Veri envanteri](docs/reproducibility/datasets.json) · [Kaynak kurulumları ve bölümler](docs/reproducibility/data-sources.md) · [Araştırma komutları](docs/reproducibility/research-replay.md) · [Değişiklikler](CHANGELOG.md) · [Push öncesi durum](docs/reproducibility/push-readiness.md)

## Temiz uygulama kurulumu

Windows PowerShell 7 veya Linux Bash kullan. Yerel bir klasöre klonla. Aşağıdaki göreli yollar depo kökünden çalışır. `research/phase-5` komutu ancak dal ekip deposunda yayımlandıktan sonra çalışır.

```text
git clone -b research/phase-5 https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application.git
cd AI-Based-Multi-Level-Sales-Forecasting-Application
```

- Python 3.12 ve uv 0.11.7. Uygulamanın tam Python sürüm çözümü [uv.lock](backend/uv.lock) içinde.
- Node.js 24, dağıtımla gelen npm ve `npm ci`. React, Vite, TypeScript ve diğer kesin paket sürümleri [package-lock.json](frontend/package-lock.json) içinde.
- PostgreSQL 16. Yerel PostgreSQL veya Docker Compose v2 kullanabilirsin. Git ve curl da PATH üzerinde olmalı.
- İlk paket kurulumu ağ erişimi ister. Sentetik fixture ile ayrıca veri arşivi indirmeden başlatabilirsin.

İlk kurulumda `.env.example` dosyasını `.env` olarak kopyala. `POSTGRES_PASSWORD` ve `APP_DB_PASSWORD` için birbirinden farklı yerel parolalar gir. Mevcut `.env` kullanıyorsan sahibi ve veritabanı ayarlarını koru, yeni `APP_DB_*` alanlarını ekle. Compose, API ve worker konteynerlerine yalnız uygulama kimliğini verir.

### Docker Compose

```text
docker compose up --build -d --wait
docker compose ps
docker compose logs --tail 50 api worker db
```

Windows'ta `curl.exe`, Linux'ta `curl` ile `http://127.0.0.1:8000/api/v1/health/ready` adresinden 200 yanıtı bekle. Arayüz için `npm --prefix frontend ci` ve `npm --prefix frontend run dev` çalıştır, ardından `http://localhost:5173` adresini aç. Servisleri durdurmak için `docker compose down` kullan. `-v` veritabanı ve model volume’larını kaldırır.

### Yerel PostgreSQL ve servisler

PostgreSQL 16 çalışırken yerel PostgreSQL yöneticisi olarak `psql -h 127.0.0.1 -U postgres -d postgres` ile bağlan. Linux dağıtımında yerel yönetici kimlik doğrulaması farklıysa, kendi dağıtımındaki PostgreSQL yönetici hesabıyla oturum aç. Yeni makinede aşağıdakileri bir kere çalıştır. `\password` parolayı etkileşimli alır. Aynı değeri `.env` dosyasına gir.

```sql
CREATE ROLE sales_forecasting LOGIN CREATEROLE;
\password sales_forecasting
CREATE DATABASE sales_forecasting OWNER sales_forecasting;
```

Mevcut native kurulumda göç rolünü bir PostgreSQL yöneticisi kontrol eder. `CREATEROLE` yetkisi, uygulama rolünü ilk kez yaratan ve yöneten göç rolüne gerekir. Bu yetkiyi uygulama oturumuna vermeyin.

Depo kökünden paketleri kur ve şemayı oluştur. Göç komutu `APP_DB_USER` ile belirtilen ayrı oturumu oluşturur ve gerekli izinleri verir. API ve worker için `.env.runtime` oluştur. Bu dosyaya yalnız `PGHOST`, `PGPORT`, `POSTGRES_DB`, `APP_DB_USER`, `APP_DB_PASSWORD` ve kullanıyorsan `ENABLE_IOWA` yaz. Uygulama değerlerini `.env` dosyasındaki karşılıklarıyla eşleştir. Kalan üç servis komutunu ayrı terminallerde çalıştır.

```text
uv sync --project backend --locked --extra data --extra forecasting
npm --prefix frontend ci
uv run --project backend --locked --extra data --extra forecasting --env-file .env python -m app.migrate
uv run --project backend --locked --extra data --extra forecasting --env-file .env.runtime python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
uv run --project backend --locked --extra data --extra forecasting --env-file .env.runtime python -m app.worker
npm --prefix frontend run dev
```

`PGHOST`, `PGPORT` ve `POSTGRES_DB` yerel PostgreSQL bağlantısıyla eşleşmeli. Native API portu üstteki `--port` argümanından, Compose host portu `API_PORT` değerinden gelir. Aynı PostgreSQL kümesinde birden fazla kurulum için farklı `APP_DB_USER` adları kullan. [Linux ve Compose doğrulaması](final-delivery/INSTALLATION-GUIDE.md#linux-ve-compose-doğrulaması)

## PostgreSQL veri aktarımı

Sentetik şirket demosu 25 satır içerir. Aşağıdaki komut API üzerinden geçerli CSV ve metadata'yı tek işlemde aktarır. Windows'ta `curl` için `curl.exe` kullan. Başarı yanıtındaki dataset kimliğini eğitim için sakla. Gerçek veriyi kullanırken de önce canonical hazırlama, sonra API aktarımı yap.

```text
curl --fail-with-body -F 'file=@data/fixtures/company_demo.csv;type=text/csv' -F 'metadata=<data/fixtures/company_demo.metadata.json' http://127.0.0.1:8000/api/v1/datasets/import
```

UCI arşivini indirip doğrula ve workbook'u ayır. Ardından canonical CSV ve profil üret. Komutlar Linux Bash ve Windows PowerShell 7.4+ üzerinde kullanılabilir. Daha eski PowerShell 7 sürümlerinde profil çıktısını `Set-Content -Encoding utf8` ile kaydet.

```text
uv run --no-project --python 3.12 python scripts/research_data.py download online-retail-ii-zip
uv run --no-project --python 3.12 python scripts/research_data.py verify --deep online-retail-ii-zip
uv run --no-project --python 3.12 python scripts/research_data.py extract-retail
uv run --project backend --locked --extra data python -m app.retail_workbook data/raw/online_retail_II.xlsx data/canonical/online_retail_II.csv --verify-uci-coverage --verify-repeatability > data/canonical/online_retail_II.profile.json
uv run --no-project --python 3.12 python scripts/research_data.py verify online-retail-ii-v1
uv run --no-project --python 3.12 python scripts/research_data.py retail-metadata
curl --fail-with-body -F 'file=@data/canonical/online_retail_II.csv;type=text/csv' -F 'metadata=<data/canonical/online_retail_II.metadata.json' http://127.0.0.1:8000/api/v1/datasets/import
```

Arayüzden aktaracaksan canonical CSV ile üretilen metadata JSON'u birlikte seç. `canonical_sha256` doğrulanan CSV'ye, `source.raw_sha256` workbook'a karşılık gelir. `coverage.complete_months` 2009-12–2011-11, `partial_months` yalnız 2011-12. Profil dosyası araştırma girişidir. [Metadata sözleşmesi](docs/contracts/data-v1.md) · [PostgreSQL yedekleme ve geri dönüş](README.md#compose-yedeği-ve-geri-yükleme)

## Uygulama modelini yeniden çalıştırma

API ve worker hazırken arayüzden dataset seçip eğitim başlat. Aynı işlemi API'de çalıştırmak için aşağıdaki JSON'u geçici bir dosyaya yaz, dataset kimliğini kendi aktarımından al ve gönder. Eğitim için dört kapsam `company`, `country`, `product`, `customer`. Şirket dışı kapsamlarda `entity_id` ekle ve önce uygunluk endpoint’ini kontrol et.

```json
{
  "dataset_id": "11111111-1111-1111-1111-111111111111",
  "scope": "company",
  "target": "revenue",
  "experiment_version": "1"
}
```

```text
curl --fail-with-body -H 'Content-Type: application/json' --data-binary @artifacts/evaluations/training-request.json http://127.0.0.1:8000/api/v1/training-runs
```

Training run ID ile `GET /api/v1/training-runs/{id}` çağır. İş tamamlanınca model kimliğini `POST /api/v1/forecast-runs` ile kullan. Tahmin isteğine dataset, model, kapsam, hedef ve `fiscal_start` ekle. Ayrıntılar [API sözleşmesinde](docs/contracts/api-v1.md). Araştırma tekrarları için [ayrı çalışma akışını](docs/reproducibility/research-replay.md) kullan.

## Kontroller ve paylaşım

```text
node --test scripts/contracts.test.mjs
npm --prefix frontend run build
uv run --project backend --locked ruff check backend
uv run --project backend --locked ruff format --check backend
uv run --project backend --locked --extra data --extra forecasting --with-requirements docs/reproducibility/requirements-research.lock.txt python -m pytest backend/tests
uv run --no-project --python 3.12 python scripts/check_team_push.py --against origin/main
uv run --no-project --python 3.12 python scripts/check_team_push.py --against origin/main --staged
```

DB entegrasyon testleri için [ayrı test PostgreSQL’i](README.md#ayrı-postgresql-test-ortamı) başlat ve `TEST_DATABASE_URL` değerini yalnız test terminaline ver. Git değişikliklerini ayrıca elle incele. Ham dosya, müşteri/işlem düzeyinde çıktı, yerel test arşivi, model ağırlığı, veritabanı yedeği ve `.env` dosyası kendi makinesinde kalır. Tüketilmiş testleri yeniden çalıştırdığında sonucu tarihsel tekrar olarak kaydet.
