# Final proje durumu

30 Kasım 2026 · Teknik temel `912e37c` · Ayrı yerel dal `codex/final-validation`.

**Windows demo ve akademik ekip incelemesi hazır.** Çekirdek özgün akış, opt-in Iowa akışı, kayıt kalıcılığı ve ölçüm kanıtı mevcut. Tam konteyner doğrulaması ve akademik kabul açık.

## Bilimsel güvenilirlik

2024 aşama 5 ve Ocak–Ağustos 2025 için yayımlanmış sekiz WAPE değeri eşleşti. Özgün 2018 ve özgün 2024 kendi protokol ve kohortlarıyla tutuldu. Korunan modeller yeniden eğitilmedi. Eylül–Aralık 2025 gerçekleşmeleri karantinada kaldı. Şirket ve ilçe dönem duyarlılığı, ürünlerde büyük hata riski ve mağaza istikrarı kanıta göre ayrı yorumlandı. [Bilimsel doğrulama](FINAL-SCIENTIFIC-VALIDATION.md) · [Overfitting](OVERFITTING-AND-GENERALIZATION-REPORT.md) · [Veri sızıntısı](DATA-LEAKAGE-AUDIT.md) · [Ürün hataları](PRODUCT-ERROR-ANALYSIS.md)

Başlangıç ve bitişte 120 yerel korunan dosyanın hash'i karşılaştırıldı. Yerelde mevcut 75 veri manifesti hash'i eşleşti. Manifestte sabitlenmiş dört DataCo, Dominick's ve M5 dosyası bu konumda bulunmadı. RAD ve SDD PDF'leri ve RAD UML kaynak arşivi ayrıca aynı hash ile doğrulandı. [Bütünlük karşılaştırması](integrity-final.json) · [Akademik kaynak kanıtı](academic-source-integrity.json)

## Teknik kalite ve değişiklik

Tek runtime değişikliği Iowa arşiv okuma istisnalarının mevcut 422 sonucuna eşlenmesidir. 176 backend, 6 sözleşme ve 10 Chrome testi, üretim derlemesi, iki profilde restart kalıcılığı ve OpenAPI eşitliği kanıtlandı. Çok yıllı 5.528.090 ham satır işlendi. 24 aylık USD ciro önceki kaynak makbuzuna uydu. [Teknik denetim](FINAL-TECHNICAL-AUDIT.md) · [Test](FINAL-TEST-REPORT.md) · [Performans](FINAL-PERFORMANCE-REPORT.md)

## Açık karar ve engeller

1. **Akademik uygunluk.** Çekirdekte ileri XGBoost eğitimi kanıtı F09 araştırma hattındadır, web seçeneği kapalıdır. FR-07 kısmi olarak işaretli. Özgün kapsam açıklaması veya değişiklik danışman ve ekip kararıdır.
2. **Dağıtım.** Bu Windows makinesinde temiz Docker/Compose ve Linux koşusu BLOCKED. Ortak ağ kullanımında ayrı en az yetkili DB rolü ve erişim denetimi gereklidir. Bu karar mimari onaya tabidir.
3. **Uzantılar ve veri.** Iowa, CatBoost, ekonomik veri, senaryolar ve bantlar isteğe bağlıdır. Uzantının tezdeki kapsamı, özel veri erişimi, model terfisi ve nihai kabul açık. Yüksek cirolu SKU çözüm adayları uygulanmadı.
4. **Paylaşım.** Mevcut dallar korunur. GitHub yayını veya birleştirme için ayrı açık onay gerekir.

## Teslim dosyaları

- [Akademik final raporu](ACADEMIC-FINAL-REPORT.pdf) · [Düzenlenebilir metin](ACADEMIC-FINAL-REPORT.md) · [Jüri soru-cevap dosyası](DEFENSE-QA.md)
- [İzlenebilirlik matrisi](REQUIREMENTS-TRACEABILITY-MATRIX.md) · [Teslim kontrol listesi](FINAL-DELIVERY-CHECKLIST.md)
- [Geliştirici rehberi](DEVELOPER-GUIDE.md) · [Tekrar üretim](EXPERIMENT-REPRODUCIBILITY-GUIDE.md) · [Sorun giderme](TROUBLESHOOTING-GUIDE.md)
