# Kurulum

Python 3.12, uv 0.11.7, Node.js 24 ve PostgreSQL 16 kullanın. Backend paketleri `backend/uv.lock`, ön yüz paketleri `frontend/package-lock.json`, isteğe bağlı araştırma paketleri `docs/reproducibility/requirements-research.lock.txt` ile kilitli. Depo paylaşılana kadar finalizasyon dalını yerel worktree’de açın.

`TEAM_GUIDE.md` içindeki PostgreSQL rolü ve veritabanı adımlarını izleyin. Depo kökünde `.env.example` dosyasından `.env` oluşturun, yerel parolayı girin. `ENABLE_IOWA=0` varsayılan değer.

```text
uv sync --project backend --locked --extra data
npm --prefix frontend ci
uv run --project backend --locked --env-file .env python -m app.migrate
```

API, worker ve frontend’i ayrı terminallerde başlatın.

```text
uv run --project backend --locked --env-file .env python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
uv run --project backend --locked --env-file .env python -m app.worker
npm --prefix frontend run dev
```

Iowa için `.env` içinde `ENABLE_IOWA=1` seçin ve API ile worker’ı yeniden başlatın. Phase 5 modellerini kullanırken worker’ı araştırma kilidiyle çalıştırın.

```text
uv run --project backend --locked --env-file .env --with-requirements docs/reproducibility/requirements-research.lock.txt python -m app.worker
```

`http://127.0.0.1:8000/api/v1/health/ready` yanıtını kontrol edin. Arayüz `http://localhost:5173`. Girdi durumları ve SHA-256 bilgileri [veri manifestinde](DATASET-MANIFEST.md).

```text
python scripts/research_data.py list
python scripts/research_data.py verify --deep online-retail-ii-zip
python scripts/research_data.py verify --deep iowa-2024
```

`data/fixtures/company_demo.csv` ve metadata dosyası sentetik Online Retail II provasını destekler. Iowa için manifestteki resmi ZIP kopyasını doğruladıktan sonra Iowa ekranında içe aktarın. Şirket reel modeli için uygun ALFRED snapshot’ını ilk eğitimden önce [API sözleşmesine](../docs/contracts/iowa-api-v1.md) göre kaydedin.

## Compose

`docker compose up --build -d --wait` varsayılan PostgreSQL, migration, API ve worker hizmetlerini çalıştırır. Ön yüz için native Node komutunu kullanabilirsiniz.

```text
docker compose -f compose.yaml -f compose.iowa.yaml up --build -d --wait
```

Iowa override dosyası ayrıca frontend ve araştırma runtime’ını kurar. Kapatırken `docker compose down` kullanın. Kalıcı volume’ları koruyun. [Koşu kanıtı ve açık ortamlar](TEST-REPORT.md)
