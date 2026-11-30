# Final teslim kontrol listesi

| Kabul kapısı | Durum | Kanıt |
| --- | --- | --- |
| Özgün dallar, modeller, mühürler ve veri | PASS | Başlangıç ve final SHA karşılaştırması. Onaylı RAD, SDD ve UML kaynakları ayrıca doğrulandı. |
| 2018, özgün 2024, Aşama 5 2024 ve 2025 dönem ayrımı | PASS | [Bilimsel rapor](FINAL-SCIENTIFIC-VALIDATION.md) · [Sayısal kanıt](scientific-evidence.json) |
| Kalite denetimi ve güvenli düzeltme | PASS | [Teknik rapor](FINAL-TECHNICAL-AUDIT.md) · [Final testleri](FINAL-TEST-REPORT.md) |
| Çekirdek v1 API ve iş kalıcılığı | PASS | [Native ve OpenAPI kanıtı](native-evidence.json) · [API sözleşmesi](../../docs/contracts/api-v1.md) |
| 24 aylık çok yıllı Iowa işletim kanıtı | PASS | [Performans](FINAL-PERFORMANCE-REPORT.md) |
| Özgün RAD/SDD/UML izlenebilirliği | İncelendi | [32 özgün gereksinim ve üç uzantı](REQUIREMENTS-TRACEABILITY-MATRIX.md) |
| FR-07 web eğitimi | PASS | Üç uygun kapsamda worker karşılaştırması ve canlı ürün testi. [Test kapsamı](FINAL-TEST-REPORT.md) |
| Asgari yetkili ayrı çalışma rolü | PASS | İki profil altında gerçek bağlantı, izin retleri ve geçici COPY. [Test kapsamı](FINAL-TEST-REPORT.md) |
| Docker, Compose ve Linux | BLOCKED | Statik kontroller geçti. Yerel motor ve Linux dağıtımı yok. [Ekip doğrulaması](../INSTALLATION-GUIDE.md#linux-ve-compose-doğrulaması) |
| Ayrı akademik rapor ve özgün yönetici özeti | Hazır | [Akademik rapor](ACADEMIC-FINAL-REPORT.pdf) · [Korunan dört sayfalık özet](../FINAL-PROJECT-REPORT.pdf) |
| Jüri hazırlığı | Hazır | [Soru-cevap ve kanıtları](DEFENSE-QA.md) |
| Ekip ve danışman onayı | Açık | [Yetki ve kapsam kararları](FINAL-PROJECT-STATUS.md) |

## Rehber eşleştirmesi

- [README](../../README.md) ve [ekip başlangıcı](../../TEAM_GUIDE.md)
- [Kurulum](../INSTALLATION-GUIDE.md) ve [kullanıcı rehberi](../USER-GUIDE.md)
- [Geliştirici, veri tabanı ve model rehberi](DEVELOPER-GUIDE.md)
- [Özgün API](../../docs/contracts/api-v1.md) ve [Iowa API](../../docs/contracts/iowa-api-v1.md)
- [Veri manifesti](../DATASET-MANIFEST.md) ve [deney tekrar üretimi](EXPERIMENT-REPRODUCIBILITY-GUIDE.md)
- [Test](FINAL-TEST-REPORT.md) ve [performans](FINAL-PERFORMANCE-REPORT.md)
- [Demo](../DEMO-GUIDE.md), [sorun giderme](TROUBLESHOOTING-GUIDE.md) ve [sınırlamalar](../KNOWN-LIMITATIONS.md)

## Onay sonrası işlem sırası

1. İzole Windows demosunu ekipçe tekrarlayın ve akademik rapor metnini kontrol edin.
2. Danışman ve ekip Iowa uzantısının sunumdaki yerini ve özel veri erişimini karara bağlasın.
3. Temiz Compose ve Linux doğrulamasını yetkili makinede kaydedin. Dış ağ erişimi talep edilirse uygulama düzeyindeki erişim kararını ayrıca değerlendirin.
4. Onaylı final paketi belirlenince varsa GitHub işlemi ayrı kullanıcı izniyle yürütülür.

[Başlangıç bütünlüğü](integrity-start.json) · [Kapanış bütünlüğü](closure-integrity.json) · [Akademik kaynak bütünlüğü](academic-source-integrity.json)
