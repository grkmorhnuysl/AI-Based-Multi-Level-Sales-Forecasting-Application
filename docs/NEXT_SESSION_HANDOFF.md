# ASTRA · yeni oturum

## Uygulama devri · 16 Aralık 2026

Araştırma temel sürümü 40968d4. AutoML değişiklikleri çalışma ağacında. Önceden var olan değişiklikleri koru. Push yapılmadı. Aşağıdaki 15 Aralık araştırma notu tarihsel kayıttır.

- [Mimari](AUTOML_ARCHITECTURE.md), [20 aday](AUTOML_MODEL_REGISTRY.md), [karar kuralları](AUTOML_SELECTION_POLICY.md), [doğrulama](AUTOML_VALIDATION_REPORT.md) ve [kurulum](REPRODUCIBILITY.md) ile başla.
- 007 göçü, automl-v1 iş akışı ve web profili birlikte kullanılmalı. Klasik akış ve F09 korundu. 156 backend ve 18 Chrome testi geçti. Kısa Online Retail II tarihçesi tek başlangıç sağlar. Dört örnek seride yeni terfi yok.
- Son temiz denemede Compose proje adı automlcleanrelease, web portu 15382, API portu 18382. Bu test ortamı ayrı bir kopyadır. Yeni geliştirmeleri depo kökünden yeniden derle. Aktif model dosyaları ve veritabanı birlikte korunmalıdır.
- Bir sonraki bilimsel adım yeni bir kaynak için önceden kilitlenmiş bağımsız dönem ve D01 segment kontrolleridir. Yeni satışlar geldiğinde aynı kaynak kimliğini kullan. Mevcut tek seri eşiği tüm kataloğa genellenemez. Kapalı yılları açma.
