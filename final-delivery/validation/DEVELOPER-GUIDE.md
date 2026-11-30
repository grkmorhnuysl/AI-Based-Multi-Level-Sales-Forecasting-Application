# Geliştirici, veri tabanı ve model rehberi

Temiz Windows kurulumunda Python 3.12, uv 0.11.7, Node 24 ve PostgreSQL 16 kullanıldı. Uygulama `backend/uv.lock`, arayüz `frontend/package-lock.json`, isteğe bağlı araştırma `docs/reproducibility/requirements-research.lock.txt` ile sabit. Depodaki ayarların yerel eşdeğeri `.env.example` içindedir. Kendi benzersiz DB parolanızı oluşturun ve `.env` dosyasını sürüm kontrolünün dışında tutun. [Kurulum ve ortam değişkenleri](../INSTALLATION-GUIDE.md) · [Ekip rehberi](../../TEAM_GUIDE.md)

## Kod ve API

- `backend/app/main.py` özgün v1 API ve isteğe bağlı rotalara giriş. `backend/app/worker.py` farklı süreçte kuyruk işler. `frontend/src/routes` kullanıcı akışları. `frontend/src/api.ts` hata, polling, iptal ve API adaptörü.
- Varsayılan Online Retail II için `ENABLE_IOWA=0`. Iowa için `ENABLE_IOWA=1` hem API hem worker süreç ömrü boyunca aynı ayarlanır. Farklı para birimleri ve coğrafya alanları profil sözleşmesinden gelir. [Özgün API](../../docs/contracts/api-v1.md) · [Iowa API](../../docs/contracts/iowa-api-v1.md)
- Şema `python -m app.migrate` ile sırayla uygulanır. API ve worker için ayrı runtime rolü, yalnız kullanılan tablolara okuma ve ekleme ile iş durumlarına gerektiğinde sütun bazında güncelleme yetkisi alır. Iowa COPY için geçici tablo açabilir. Şema oluşturma, silme, TRUNCATE ve migration kaydı erişimi verilmez. [Kurulum](../INSTALLATION-GUIDE.md) · [ER ve sıra diyagramları](../SDD-DRAFT.md)

## Model ve kaynak doğrulama

Eğitim penceresi, seri kimliği, sürüm, eğitim hedefi ve SHA-256 mevcut model kayıtlarıyla ilişkilidir. Iowa sabit başlangıç çıktısı PostgreSQL'de hash ile saklanır. Eksik bilinilebilir CPI veya gerekli tarihçe, opt-in profilde açık fallback sebebi verir. İsteğe bağlı araştırma bağımlılıklarını yalnız gerekli servis ortamına kurun.

İşlem provasında sentetik canonical CSV ve metadata kullanın. Ham kaynak ve arşiv kurulumu için yerel göreli yollar, lisans ve SHA-256 kaydı envanterde. [Envanter](../DATASET-MANIFEST.md) · [Tekrar üretim](EXPERIMENT-REPRODUCIBILITY-GUIDE.md)

## Test

Uygulamadan ayrı bir PostgreSQL veritabanı ve model klasörü seçin. `TEST_DATABASE_URL` test DB'sine işaret etmeli. Rol entegrasyon testi için `TEST_DATABASE_ADMIN_URL` değerini de yalnız geçici veritabanı ve rol oluşturulabilen test kümesine yöneltin. Windows'ta mühür testi için kısa ve benzersiz bir `--basetemp` kullanın. Repo kökünden çalıştırın.

```text
uv sync --project backend --locked --extra data --extra forecasting
npm --prefix frontend ci
uv run --project backend --locked --extra data --extra forecasting --with-requirements docs/reproducibility/requirements-research.lock.txt python -m pytest backend/tests -q
node --test scripts/contracts.test.mjs
npm --prefix frontend run build
npm --prefix frontend run test:e2e
```

Tarayıcı koşusu için API, worker ve Vite ön yüzünü ayrı başlatın. Iowa dahil koşuda `E2E_IOWA=1`. Kurulu Chrome için `PLAYWRIGHT_CHANNEL=chrome`. [Belgelendirilmiş demo](../DEMO-GUIDE.md) · [Hata giderme](TROUBLESHOOTING-GUIDE.md)
