# Sales Forecasting

Yapay zekâ tabanlı çok seviyeli satış tahmin sistemi.

## Mevcut aşama

F00 sözleşmeleri, React arayüzü ve PostgreSQL, API ve worker servis iskeletleri hazır. İlk uygulama hedefi canonical CSV → atomik kayıt → şirket baseline → saklanan 12 aylık sonuçtur.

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
`npm run build` kullan. Worker şu an iş yürütmeden bekler.
`docker compose down` servisleri durdurur ve veritabanı volume'unu korur.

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

Script önce `uv sync --locked` ile backend sanal ortamını kurar; ardından Ruff lint, format kontrolü ve Pytest çalıştırır. Bir adım başarısızsa durur.
Bağımlılık çözümü `backend/uv.lock` ile takip edilir. Sanal ortam Git'e eklenmez.

Tek tek çalıştırmak veya biçimlendirmeyi uygulamak için:

```powershell
cd backend
uv sync --locked
uv run --locked --no-sync ruff check .
uv run --locked --no-sync ruff format .
uv run --locked --no-sync pytest
```

Bu aşamada kurulum testi ortak Python paketinin ortamdan import edilebildiğini kontrol eder; iş mantığı ve servis testleri ilgili geliştirmelerle eklenecek.
Node/PostgreSQL ve uygulama bağımlılıklarının uyumu ilgili F01 işlerinde doğrulanacak.

## Veri ve atıf

Fixture dosyaları ekip için oluşturulmuş sentetik örneklerdir; UCI verisi veya gerçek model başarısı değildir.
Gerçek UCI Online Retail II kaynağı F02'de indirilecek; kaynak URL, lisans/atıf, indirme zamanı ve hash manifestte tutulacak.
Kaynak referansı: https://archive.ics.uci.edu/dataset/502/online+retail+ii
Ham veri, modeller ve DB yedekleri Git'e eklenmez. Gerçek müşteri kimlikleri test fixture'larına veya loglara kopyalanmaz.

## GitHub

Depo sınırı bu klasördür; üst klasördeki analiz belgeleri taşınmaz.
Uzak depo: https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application
`origin` bu adrese bağlıdır. Uzak depodaki ilk yol haritası commit'i ve kök `GELISTIRME_YOL_HARITASI.md` dosyası birleştirilerek korundu.

## Sonraki iş

F01.03: React + TypeScript iskeleti, route yapısı ve paket yöneticisi kilidi. Sonrasında FastAPI health/readiness, PostgreSQL, ayrı worker, Compose ve CI.
Resmi teslim tarihi ve onaylı RAD sürümü için ekip teyidi açık; geçici çalışma hedefi yol haritasındaki Ocak 2027 tarihleridir.
