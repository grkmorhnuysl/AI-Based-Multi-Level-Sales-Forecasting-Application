# Sales Forecasting

Yapay zekâ tabanlı çok seviyeli satış tahmin sistemi.

## Mevcut aşama

5 Kasım 2026: F00 sözleşmeleri ve F01.02 backend geliştirme ortamı hazır. İlk uygulama hedefi canonical CSV → atomik kayıt → şirket baseline → saklanan 12 aylık sonuçtur.
Bu aşamada API, UI, veritabanı ve worker henüz çalıştırılabilir değildir.

## Klasörler

- backend/: kurulabilir ortak Python paketi; FastAPI ve worker giriş noktaları sonraki işlerde eklenecek.
- frontend/: React + TypeScript (F01'de kurulacak).
- docs/contracts/: canonical veri, API, enum ve deney sözleşmeleri.
- docs/decisions/: K01–K12 kararları ve açık teyitler.
- docs/evidence/: doğrulama kayıtları.
- data/fixtures/: küçük, tamamen sentetik örnekler.
- scripts/: bağımlılıksız sözleşme kontrolü.
- docs/GELISTIRME_YOL_HARITASI.md: kaynak planın bu depodaki takip kopyası.
- docs/STATUS.md: bu çalışma oturumunun durumu.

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
