# Final teknik denetim

30 Kasım 2026. İlk inceleme `912e37c` tabanında yapıldı. Kapanış, `codex/final-validation` dalında özgün ileri eğitim yolunu ve ayrılmış PostgreSQL rolünü tamamladı. Canlı uygulama denemeleri yerel PostgreSQL ve sentetik kayıtlarla çalıştı.

## Bulgular

| Önem | Bulgu | Sonuç ve durum |
| --- | --- | --- |
| Critical | İncelenen native akışlarda veri kaybı veya korunmuş model değişikliği saptanmadı | Sonuç yerel kapsama ait. Kurulum ve üretim ağındaki bütün olasılıklar için güvence vermez. |
| High | Önceki Compose varsayılanında migration ve çalışma servisleri aynı PostgreSQL rolüne bağlıydı. | NFR-07 kapatıldı. Yerel uygulama rolünde DDL, silme, TRUNCATE ve migration günlüğü engellendi. Genel ağ erişimi, FR-19 kararına tabidir. |
| Medium | Iowa sıkıştırma okumasındaki DeflateError/EOFError, mevcut okunamadı sınıflandırmasına düşmeyebiliyordu. | Düzeltildi. Kitaplık hata ayrıntısı açığa çıkmadan 422 ve rollback doğrulandı. |
| Medium | Önceki UC-04 ekranı F09 baseline kararı nedeniyle XGBoost eğitim seçeneğini de kapatmıştı. | FR-07 kapatıldı. Web ve worker uygun kohortta adayı eğitir, iki baseline ile karşılaştırır ve sonucu doğrulama olarak kaydeder. |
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

**QA-02** · RAD T3 ve UC-04 T7 ile SDD §4.5.1 karşılaştırıldı. Ülke, ürün ve müşteri için aynı 20 seri/100 satır kapısı, dört dondurulmuş yapılandırma, özyinelemeli tahmin ve aynı %5 MAE ile artmayan RMSE koşulu uygulandı. Karar ve özet `training_run.cohort`, en iyi adayın hash'li booster'ı ve karşılaştırma ayrıntıları mevcut doğrulama dosyasına yazılır. Bu yol bağımsız test satırı eklemez. Şirket, F09 veya normal baseline demo akışları mevcut yayın politikasını izler.

**QA-03** · Ayrı API/worker kimliği, SCRAM giriş ve kullanılan tablolara sınırlı izinler. Migration sahibiyle bir defalık kurulum ve yinelenen çalıştırma doğrulandı. Var olan şema geçişi gerekmiyor. Rolleri kaldırmadan servis yapılandırmasını eski yerel ayara çevirmek için aynı worktree'de bu değişikliğin geri alma commit'i alınabilir. Bekleyen XGBoost doğrulama işlerini dönüşten önce tamamlayın.

[Yerel kanıt](native-evidence.json) · [Gereksinimler](REQUIREMENTS-TRACEABILITY-MATRIX.md) · [Test raporu](FINAL-TEST-REPORT.md)
