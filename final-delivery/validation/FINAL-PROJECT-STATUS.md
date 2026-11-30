# Final proje durumu

30 Kasım 2026 · Kapanış öncesi doğrulama temeli `31bd1ec` · Ayrı yerel dal `codex/final-validation`.

**Windows demo ve akademik ekip incelemesi hazır.** Çekirdek özgün akış, opt-in Iowa akışı, kayıt kalıcılığı ve ölçüm kanıtı mevcut. Tam konteyner doğrulaması ve akademik kabul açık.

## Bilimsel güvenilirlik

2024 aşama 5 ve Ocak–Ağustos 2025 için yayımlanmış sekiz WAPE değeri eşleşti. Özgün 2018 ve özgün 2024 kendi protokol ve kohortlarıyla tutuldu. Korunan modeller yeniden eğitilmedi. Eylül–Aralık 2025 gerçekleşmeleri karantinada kaldı. Şirket ve ilçe dönem duyarlılığı, ürünlerde büyük hata riski ve mağaza istikrarı kanıta göre ayrı yorumlandı. [Bilimsel doğrulama](FINAL-SCIENTIFIC-VALIDATION.md) · [Overfitting](OVERFITTING-AND-GENERALIZATION-REPORT.md) · [Veri sızıntısı](DATA-LEAKAGE-AUDIT.md) · [Ürün hataları](PRODUCT-ERROR-ANALYSIS.md)

120 korunan dosya kapanışta yeniden SHA-256 ile doğrulandı. Önceki manifestle fark yok. Yerelde mevcut 75 veri manifesti hash'i eşleşti. Daha önce erişilemeyen dört DataCo, Dominick's ve M5 girdisinin durumu aynı. RAD ve SDD PDF'leri ile RAD UML arşivi önceki akademik kaynak denetiminde doğrulandı. [Kapanış bütünlüğü](closure-integrity.json) · [Akademik kaynak kanıtı](academic-source-integrity.json)

Ekip inceleme dalına, 2020–2023 geliştirme pencerelerinde yürütülen doğrudan aşırı uyum denetimi eklendi. Denetim eğitim ve doğrulama kayıplarını, CatBoost karmaşıklığını, şirket modelinin trend sönümünü ve yüksek cirolu SKU’larda hedef normalizasyonunu inceliyor. Uygulama modelleri ve tarihsel test sonuçları önceki kayıtlarıyla korunuyor. [Denetim raporu ve tekrar üretim paketi](../../docs/evidence/iowa-direct-overfit/README.md)

## Teknik kalite ve değişiklik

FR-07 için ülke, ürün ve müşteri ekranında havuzlanmış XGBoost adayı ve Naive/Seasonal Naive birlikte çalışır. Eski menü F09 baseline kararı nedeniyle eğitim seçeneğini de kapatıyordu. Yeni yol aynı kohort, kronolojik dönem ve seçim eşiğini kullanır. Aday doğrulaması ayrı kaydedilir. Demo modeli mevcut F09 seçimini ve yayın kuralını izler.

NFR-07 için migration sahibi ile API/worker oturumu ayrıldı. PostgreSQL 16 üzerinde iki profilin çalışma akışı, geçici COPY ve yetki retleri doğrulandı. Compose/Linux yapılandırması statik kontrolden geçti. Önceki çok yıllı koşuda 5.528.090 Iowa ham satırı ve 24 ay doğrulanmıştı. Kapanış koşusu sentetik fixture kullandı. [Teknik denetim](FINAL-TECHNICAL-AUDIT.md) · [Test](FINAL-TEST-REPORT.md) · [Performans](FINAL-PERFORMANCE-REPORT.md)

## Açık karar ve engeller

1. **Özgün gereksinimler.** 32 maddenin 27'si tamamlandı. FR-18 ve NFR-08 kısmi, NFR-12 BLOCKED. İsteğe bağlı FR-19 onay bekliyor, FR-20 uygulanmadı. [İzlenebilirlik](REQUIREMENTS-TRACEABILITY-MATRIX.md)
2. **Dağıtım.** Docker, Podman ve etkin Linux dağıtımı bulunmadığından temiz Compose/Linux koşusu BLOCKED. Ortak ağda uygulamaya erişim yerel demo kapsamından ayrı bir karardır. [Ekip doğrulaması](../INSTALLATION-GUIDE.md#linux-ve-compose-doğrulaması)
3. **Uzantılar ve veri.** Iowa, CatBoost, ekonomik veri, senaryolar ve bantlar isteğe bağlıdır. Uzantının tezdeki kapsamı, özel veri erişimi, model terfisi ve nihai kabul açık. Yüksek cirolu SKU çözüm adayları uygulanmadı.
4. **Paylaşım.** Mevcut dallar korunur. GitHub yayını veya birleştirme için ayrı açık onay gerekir.

## Teslim dosyaları

- [Akademik final raporu](ACADEMIC-FINAL-REPORT.pdf) · [Düzenlenebilir metin](ACADEMIC-FINAL-REPORT.md) · [Jüri soru-cevap dosyası](DEFENSE-QA.md)
- [İzlenebilirlik matrisi](REQUIREMENTS-TRACEABILITY-MATRIX.md) · [Teslim kontrol listesi](FINAL-DELIVERY-CHECKLIST.md)
- [Geliştirici rehberi](DEVELOPER-GUIDE.md) · [Tekrar üretim](EXPERIMENT-REPRODUCIBILITY-GUIDE.md) · [Sorun giderme](TROUBLESHOOTING-GUIDE.md)
