# Final proje durumu

30 Kasım 2026 · Ekip inceleme taslağı · `feature/final-project-integration`

## Özgün akademik kapsam

Online Retail II’nin GBP veri yükleme, PostgreSQL, eğitim, dört kapsamlı tahmin, değerlendirme ve kayıtlı sonuç akışı Windows native ortamda çalıştı. Geçmiş ekranına trend ve takvim ayı ortalamaları eklendi ve Chrome’da doğrulandı. Özgün RAD’ın 18 zorunlu ve önerilen işlevsel maddesinin her biri kod ve test kanıtıyla eşlendi. İki `Could` maddesi rol yönetimi ve zamanlanmış yeniden eğitimle ilgilidir. Final Compose ve Linux doğrulaması açık. [Gereksinim izlenebilirliği](REQUIREMENTS-TRACEABILITY.md) · [Test raporu](TEST-REPORT.md)

## Araştırma uzantısı

- Iowa USD profili ayrı seçenek olarak açılır. İlçe FIPS, SKU ve müşteri mağazası kimlikleri kaynak bağlamıyla saklanır. CSV/ZIP, hash kontrolü, COPY ve toplulaştırma çalıştı.
- Dört kapsamlı sabit başlangıç ve 1–12 ay çalışır. Naive ve seasonal naive kullanılabilir. Aşama 5 yöntemleri şirket reel düzeyini ve üç boyutta CatBoost kod yolunu içerir. Dört yöntem aynı sentetik girdiyle araştırma işlevleriyle eşleşti.
- Zamanında bilinen CPI snapshot’ı, satış fallback’i, geliştirme aralıkları, senaryo varsayımları ve ayrı sonuç kayıtları eklendi. Model çıktı paketi ve provenance kalıcıdır. Eğitilmiş CatBoost ağırlıklarını bağımsız yeniden kullanılabilir CBM olarak dışa aktarma açık.
- Gerçek 2024 arşivinde 2.587.992 kabul edilen işlemle aktarım, CPU/RAM örneklemesi ve kayıtlı tahmin testi tamamlandı. Ayrı 60 aylık gerçek geliştirme panelinde dört Aşama 5 yöntemi çalıştı. Çok yıllı ham arşivin tek yüklemesi ve eşzamanlı kullanıcı yükü açık. [Performans raporu](PERFORMANCE-REPORT.md)

## Bilimsel kayıt ve kararlar

2018, 2024 ve 2025 Ocak–Ağustos önceki testlerdir. 2025 Ocak–Ağustos sınırlı sekiz aylık test, 2025 Eylül–Aralık karantinadır. Mühürlü sonuçlar değişmedi. Varsayılan model terfisi, tez kapsamı, haricî kaynak ve senaryo akademik beyanları, özel arşiv paylaşımı ve nihai kabul ekip ve danışman incelemesi bekler. [Karar kaydı](../docs/finalization/DECISIONS.md)

60 sayfalık araştırma raporunun 31–35. sayfalarındaki yazılıma geçiş ve ekip kurulum işleri bu dalda karşılandı. Sapma, kuyruk hatası, ürün–mağaza ilişkisi ve hiyerarşi araştırma adayları kapsam dışı optimizasyon olarak açık kaldı. Bu sürüm için yeni bağımsız test veya yöntem taraması yapılmadı.

## Teslim dosyaları

- [Final proje raporu](FINAL-PROJECT-REPORT.pdf) · [Sunum](PRESENTATION.pptx) · [Poster](POSTER.pdf)
- [RAD taslağı](RAD-DRAFT.md) · [SDD taslağı](SDD-DRAFT.md) · [Diyagram kaynakları](diagrams)
- [Kurulum](INSTALLATION-GUIDE.md) · [Kullanıcı kılavuzu](USER-GUIDE.md) · [Demo](DEMO-GUIDE.md)
- [Veri manifesti](DATASET-MANIFEST.md) · [API](../docs/contracts/iowa-api-v1.md) · [Sınırlamalar](KNOWN-LIMITATIONS.md)
- [Sürüm ve geri dönüş](RELEASE-NOTES.md) · [PR taslağı](PULL-REQUEST-DRAFT.md) · [Devir](HANDOFF.md)

Native demo ve ekip incelemesi için yerel sürüm adayı hazırdır. Nihai akademik teslim kararı ve yayımlama açık. `main` ve `research/phase-5` referansları başlangıç commit’lerinde. Push ve merge işlemleri kullanıcı onayı bekler.
