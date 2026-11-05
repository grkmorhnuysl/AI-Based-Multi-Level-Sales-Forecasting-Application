# Sales Forecasting

Yapay zekâ tabanlı çok seviyeli satış tahmin sistemi.

## Mevcut aşama

5 Kasım 2026: F00 sözleşme başlangıcı. İlk uygulama hedefi canonical CSV → atomik kayıt → şirket baseline → saklanan 12 aylık sonuçtur.
Bu aşamada API, UI, veritabanı ve worker henüz çalıştırılabilir değildir. F01 sonraki iştir.

## Klasörler

- backend/: FastAPI ve worker (F01'de kurulacak).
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
Python/Node/PostgreSQL sürümleri, bağımlılık lock dosyaları ve servis komutları F01'de gerçek kurulumla belirlenecek.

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

F01: Python ortamı, FastAPI health/readiness, PostgreSQL, ayrı worker, React/TypeScript, Compose ve CI.
Resmi teslim tarihi ve onaylı RAD sürümü için ekip teyidi açık; geçici çalışma hedefi yol haritasındaki Ocak 2027 tarihleridir.
