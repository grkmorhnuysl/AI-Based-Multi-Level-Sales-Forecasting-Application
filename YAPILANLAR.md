# Yapılan çalışmalar

Tarih: 5 Kasım 2026

Geliştirme, `GELISTIRME_YOL_HARITASI.md` içindeki ilk adım olan F00 sözleşme hazırlığı ile başlatıldı.

## Tamamlanan hazırlıklar

- Proje için ayrı `sales-forecasting/` klasörü oluşturuldu; mevcut analiz ve tasarım belgeleri yerinde korundu.
- Bu klasörde `main` dalıyla yerel Git deposu başlatıldı.
- Backend, frontend, veri, model çıktıları, test ve dokümantasyon klasörleri hazırlandı.
- `.gitignore` ile gizli ayarlar, bağımlılıklar, ham veri ve büyük model dosyaları Git takibi dışında bırakıldı.
- README'ye mevcut aşama, klasör yapısı, kontrol komutu ve veri/atıf kuralları yazıldı.
- Yol haritasının takip kopyası `docs/GELISTIRME_YOL_HARITASI.md` konumuna eklendi.
- K01–K12 kararları, sorumluları ve bekleyen teyitleri kaydedildi.
- Canonical CSV kolonları, zorunlu/boş bırakılabilir alanlar, tarih biçimi, para hassasiyeti ve tekrar yükleme davranışı tanımlandı.
- İlk hedef aylık pozitif satış geliri, para birimi GBP olarak belirlendi; quantity ikinci hedef olarak ayrıldı.
- Company, country, product ve customer kapsamları; hata kodları ve iş durumları tanımlandı.
- Validation/test/demo dönemleri, uygunluk eşikleri ve dört XGBoost konfigürasyonu sürümlü JSON dosyasına aktarıldı.
- API endpoint'leri, istek/yanıt davranışları, entity/model seçimi ve hata gövdesi için sözleşme taslağı yazıldı.
- Gereksinim → iş → kabul testi → kanıt izlenebilirlik tablosu oluşturuldu.
- Geçerli ve hatalı iki sentetik CSV örneği ile geçerli örneğin hash içeren metadata dosyası hazırlandı.
- Sözleşme kontrol scripti ve doğrulama kaydı eklendi.

## Doğrulama

Proje klasöründe `node --test scripts/contracts.test.mjs` çalıştırıldı: **5 test geçti, 0 test başarısız**.

Kontroller; geçerli örnek veriyi, boş opsiyonel alanları, kimliklerin korunmasını, hatalı tarihi, tekrarlanan kaynak anahtarını, yanlış gelir değerini, deney dönemlerini ve ana hedef tutarlılığını kapsıyor.

Bu kontroller üretim CSV parser'ı veya PostgreSQL transaction testi değildir. T01–T12 uygulama kabul testleri henüz tamamlanmadı.

İlk hazırlık commit'i: `5ec9ecd` — `chore: establish F00 contracts and project repository`.

## Bekleyen işler

- Resmi teslim tarihi, onaylı RAD sürümü ve ekip sözleşme incelemesi açık; F00 bütünüyle tamamlandı sayılmıyor.
- API, React arayüzü, PostgreSQL ve worker henüz çalışır durumda değil.
- Sonraki geliştirme adımı F01.03: React + TypeScript iskeleti ve route yapısı. API/worker, DB, Compose ve CI sonraki F01 işleridir.

## İkinci geliştirme — F01.02

- Python 3.12.13 ile backend için ayrı `.venv` oluşturuldu.
- `backend/pyproject.toml` ile kurulabilir ortak Python paketi tanımlandı.
- Geliştirme bağımlılıkları `backend/uv.lock` ile kilitlendi.
- Ruff lint/format ve Pytest kuruldu; paket kurulum kontrolü eklendi.
- `scripts/check-backend.ps1` ile kurulum ve kontroller tek komutta toplandı; hatada sonraki adıma geçmez.
- Windows kurulum/kontrol komutları README'ye eklendi; yerel ortam ve cache dosyaları Git dışında bırakıldı.
- Doğrulama: kilitli kurulum, Ruff lint ve format başarılı; 1 backend testi geçti. [Kanıt](docs/evidence/F01.02.md).

## GitHub bağlantısı

`origin`, https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application adresine bağlandı.
Uzak main dalındaki mevcut yol haritası commit'i yerel geçmişle birleştirildi; kökteki yol haritası korundu. Force push kullanılmaz.
GitHub e-posta gizliliği için proje yerel Git ayarında noreply adresi kullanılır; ilk push öncesinde yayımlanmamış commit'lerin e-posta bilgisi düzeltildi.

İlgili belgeler: [README](README.md), [durum kaydı](docs/STATUS.md), [kontrol kanıtı](docs/evidence/F00.md).
