# Kurulum

Python 3.12, uv 0.11.7, Node.js 24 ve PostgreSQL 16 kullanın. Backend paketleri `backend/uv.lock`, ön yüz paketleri `frontend/package-lock.json`, isteğe bağlı araştırma paketleri `docs/reproducibility/requirements-research.lock.txt` ile kilitli. Depo paylaşılana kadar finalizasyon dalını yerel worktree’de açın.

Depo kökünde `.env.example` dosyasından `.env` oluşturun ve iki farklı yerel parola girin. PostgreSQL sahibini ve `.env.runtime` dosyasını [ekip rehberine](../TEAM_GUIDE.md#yerel-postgresql-ve-servisler) göre hazırlayın. Sayfa, API ve worker varsayılan olarak Online Retail II profilini kullanır.

```text
uv sync --project backend --locked --extra data --extra forecasting
npm --prefix frontend ci
uv run --project backend --locked --extra data --extra forecasting --env-file .env python -m app.migrate
```

API, worker ve frontend’i ayrı terminallerde başlatın.

```text
uv run --project backend --locked --extra data --extra forecasting --env-file .env.runtime python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
uv run --project backend --locked --extra data --extra forecasting --env-file .env.runtime python -m app.worker
npm --prefix frontend run dev
```

Native Iowa için `.env.runtime` içinde `ENABLE_IOWA=1` seçin ve API ile worker’ı yeniden başlatın. Aşama 5 modellerini kullanırken worker’ı araştırma kilidiyle çalıştırın.

```text
uv run --project backend --locked --extra data --extra forecasting --env-file .env.runtime --with-requirements docs/reproducibility/requirements-research.lock.txt python -m app.worker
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

Iowa override dosyası ayrıca frontend ve araştırma runtime’ını kurar. Kapatırken `docker compose down` kullanın ve kalıcı volume’ları koruyun. Mevcut Compose kurulumunda `APP_DB_USER` ve `APP_DB_PASSWORD` alanlarını ekledikten sonra `docker compose up --build -d --wait` ile migration ve servisleri yeniden oluşturun. PostgreSQL sahibi ve mevcut volume aynı kalır.

## Linux ve Compose doğrulaması

Docker Compose v2 bulunan Linux makinede, ekip verilerinden ayrı bir test checkout’ı ve özel bir `.env` kullanın. Mevcut host portları doluysa test için `API_PORT` ve `FRONTEND_PORT` değerlerini terminal ortamına aktarın. Önce taban hizmetlerini doğrulayın.

```bash
docker compose version
docker compose -p sales-closure-base config --quiet
docker compose -p sales-closure-base up --build -d --wait
docker compose -p sales-closure-base ps -a
curl --fail "http://127.0.0.1:${API_PORT:-8000}/api/v1/health/ready"
docker compose -p sales-closure-base exec -T api python -c "from app.main import open_database; c=open_database(); print(c.execute(\"SELECT current_user, has_schema_privilege(current_user, 'public', 'CREATE'), has_table_privilege(current_user, 'public.sale', 'DELETE')\").fetchone())"
```

`migrate` hizmetinin sıfır kodla tamamlandığını ve SQL çıktısındaki rolün `APP_DB_USER` değerine eşit olduğunu kontrol edin. Her iki izin kontrolü de `False` olmalıdır. Taban tarayıcı testi için ayrı bir terminalde Vite’ı başlatın.

```bash
npm --prefix frontend ci
API_PROXY_TARGET="http://127.0.0.1:${API_PORT:-8000}" npm --prefix frontend run dev -- --host 127.0.0.1 --port "${FRONTEND_PORT:-5173}" --strictPort
```

Diğer terminalde testi çalıştırın ve Vite’ı kendi terminalinde durdurun. Sonra isteğe bağlı profili kendi proje adıyla açın.

```bash
PLAYWRIGHT_BASE_URL="http://127.0.0.1:${FRONTEND_PORT:-5173}" npm --prefix frontend run test:e2e -- --grep 'UC-04 trains'
docker compose -p sales-closure-base down
```

```bash
docker compose -p sales-closure-iowa -f compose.yaml -f compose.iowa.yaml config --quiet
docker compose -p sales-closure-iowa -f compose.yaml -f compose.iowa.yaml up --build -d --wait
docker compose -p sales-closure-iowa -f compose.yaml -f compose.iowa.yaml ps -a
curl --fail "http://127.0.0.1:${FRONTEND_PORT:-5173}/api/v1/health/ready"
```

Iowa profilinde Compose frontend adresini kullanın. Her iki tarayıcı komutunda Linux kurulumunuzdaki mevcut Chrome için `PLAYWRIGHT_CHANNEL=chrome` ekleyebilirsiniz. Tarayıcı kanıtı başarılı aktarım, XGBoost karşılaştırması, kayıtlı mali yıl tahmini ve Iowa testi sonuçlarını içermelidir.

```bash
PLAYWRIGHT_BASE_URL="http://127.0.0.1:${FRONTEND_PORT:-5173}" E2E_IOWA=1 npm --prefix frontend run test:e2e
docker compose -p sales-closure-iowa -f compose.yaml -f compose.iowa.yaml down
```

Testte Docker veya Linux hazır değilse yürütme sonucunu `BLOCKED` olarak kaydedin. [Güncel koşu kanıtı](validation/FINAL-TEST-REPORT.md)
