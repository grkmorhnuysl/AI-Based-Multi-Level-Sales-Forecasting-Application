# Geliştirme durumu — 5 Kasım 2026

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
Sıradaki açık teknik iş F01.07.
GitHub origin: https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application
Mevcut uzak main geçmişi yerel hazırlık commit'leriyle birleştirildi; kökteki yol haritası korundu.

Kanıt: [F00 kontrolleri](evidence/F00.md).
