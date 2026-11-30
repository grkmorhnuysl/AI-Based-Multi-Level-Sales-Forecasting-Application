# Final teknik denetim

30 Kasım 2026. İnceleme `912e37c` tabanlı `codex/final-validation` worktree'sinde yapıldı. Değişiklikler bir isteğe bağlı veri okuma hata yolu ve regresyon testleriyle sınırlı. Canlı örnekler yeni yerel PostgreSQL ve sentetik kayıtlarla çalıştırıldı.

## Bulgular

| Önem | Bulgu | Sonuç ve durum |
| --- | --- | --- |
| Critical | İncelenen native akışlarda veri kaybı veya korunmuş model değişikliği saptanmadı | Sonuç yerel kapsama ait. Kurulum ve üretim ağındaki bütün olasılıklar için güvence vermez. |
| High | Compose varsayılanında migration ve çalışma servisleri aynı PostgreSQL rolüne bağlı. Uygulama oturumu RAD FR-19 Could. | NFR-07 asgari yetki kısmi. Ortak ağ kullanımı için ayrı rol ve erişim kararı gerekir. Mimari değiştirilmedi. |
| Medium | Iowa sıkıştırma okumasındaki DeflateError/EOFError, mevcut okunamadı sınıflandırmasına düşmeyebiliyordu. | Düzeltildi. Kitaplık hata ayrıntısı açığa çıkmadan 422 ve rollback doğrulandı. |
| Medium | Özgün UC-04 ekranı gelişmiş XGBoost seçeneğini kapatıyor. Çekirdek API baseline yolunu doğruluyor. | FR-07 kısmi. F09 deney ve baseline koruma kararı mevcut. Akademik yorum onay gerektiriyor. |
| Medium | Temiz Docker, Compose ve Linux koşusu için motor/dağıtım yok. | BLOCKED. Yerel Windows koşusu doğrulandı. |
| Medium | Online Retail II multipart aktarımı uygulama sınırı kadar belleğe okuyor. | Küçük/orta canonical kullanım ve geçmiş ölçüm kapsandı. Eşzamanlı maksimum gövde baskısı ve üretim kaynak bütçesi açık. |
| Low | TestClient httpx deprecation ve Vite'ın bağımlılık directive uyarısı. | Final testler geçti. Sürüm güncellemesi bu denetimde yapılmadı. |
| Future improvement | Dış snapshot kaynağının yayıncı imzası, tekrar kullanılabilir CatBoost CBM, soğuk başlangıç, eşzamanlı ölçek. | Onay sonrası ayrı kapsam. Mevcut model ve teknik mimari korundu. |

## Katman incelemesi

- **Frontend ve dashboard.** React API prefiksi `/api/v1`. Hata, boş sonuç ve terminal iş durumu ayırt edilir. Tarih, miktar/ciro, model ve geçmiş akışları Chrome ile sınandı. Iowa CSV dışa aktarımı gerçek kayıtlı tahmin kullanır. Online Retail II'de tahmin API ve arayüzden okunur.
- **FastAPI ve hata sözleşmesi.** İstek kimliği, yapılandırılmış JSON, doğrulama alanları ve readiness kontrolü var. Alt API erişim kapısı korundu. DB kesintisi testinde Iowa okuma ve yükleme 503 StorageFailure döndü. İç tanı metni yanıta geçirilmedi. OpenAPI şeması tabanla eşleşti.
- **PostgreSQL ve kalıcılık.** 001–006 temiz şemada uygulandı. FK, benzersizlik, iş uyumu, atomiklik, yeniden okuma ve yeniden başlatma kanıtı mevcut. Iowa staging ve aylık sonuç aynı transaction'da yayımlanır.
- **Worker, ML ve özellikler.** Özgün iş sahipliği ve Iowa kilit testi geçti. Zaman kesimi, kohort, model/paket özeti, hata ve geri dönüş koşulları sınandı. Korunan modeller için yeniden eğitim yapılmadı. Sentetik fixture işlev testleri ayrı model klasörü kullanır.
- **Güvenlik ve veri.** Parametreli sorgular, dosya adı ve bütçe denetimleri, karantina, hash ve log alanları incelendi. Veritabanı dış ağa yayımlanmıyor. Host HTTP portları loopback ile bağlı. Kalıcı yetki incelemesi ve güncel ağ bağımlılık güvenliği taraması ayrı kanıt ister.
- **Performans ve bağımlılıklar.** Windows kilitli kurulum, TypeScript/Vite, Ruff, Python uyumluluğu ve arşiv aktarımı incelendi. Resmî npm üretim paketi sorgusunda bildirim çıkmadı. Python kontrolü sürüm uyumluluğunu kapsadı. RSS, toplulaştırma ve p95 ayrı performans raporunda kayıtlı. Compose ve Dockerfile yapılandırması statik olarak incelendi. Runtime durumu BLOCKED.

## Düzeltme kaydı

**QA-01** · `backend/app/iowa_import.py`, `backend/tests/test_iowa_extension.py`. NFR-02, NFR-07 ve opt-in EXT-01 ile ilişkili. İki okuma istisnası mevcut IowaUnreadableFile 422 yoluna eşlendi. İki yeni test tabanda 500, düzeltmeden sonra 422 gözledi. DB kesintisi regresyonu mevcut 503 davranışını doğruladı. Tam test, üretim derlemesi ve OpenAPI eşitliği geçti. Geri alma için yayımlanmamış düzeltme commit'i bu dalda geri çevrilebilir. Veritabanı göçü ve model sürümü değişmez.

[Yerel kanıt](native-evidence.json) · [Gereksinimler](REQUIREMENTS-TRACEABILITY-MATRIX.md) · [Test raporu](FINAL-TEST-REPORT.md)
