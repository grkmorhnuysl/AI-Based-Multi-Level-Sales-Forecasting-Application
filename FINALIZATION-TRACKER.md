# Finalizasyon takip kaydı

30 Kasım 2026 · Dal `feature/final-project-integration` · Taban `5ec78ed`.

| İş | Durum | Kanıt veya sonraki adım |
| --- | --- | --- |
| Korunan Git referansları | Başladı | `main` = `ca590b5`, `research/phase-5` = `5ec78ed`. Yalnız finalizasyon dalı yerelde değişir. |
| Akademik gereksinim izlenebilirliği | Açık | RAD, SDD, UML, mevcut uygulama ve test kanıtı karşılaştırılacak. |
| Iowa veri profili ve aktarımı | Açık | İsteğe bağlı USD/ilçe hattı, toplu CSV/ZIP aktarımı, kimlik doğrulaması ve karantina. |
| Model ve 1–12 aylık tahmin | Açık | Geliştirme verisi, sabit origin, sürüm, hash ve model/fallback kaydı. |
| Dış veri, aralık, senaryo | Açık | Kaynak ve bilinirlik, kalibrasyon, bağımsız kayıt ve varsayım açıklamaları. |
| Dashboard ve dayanıklılık | Açık | Gerçek PostgreSQL sonuçları, mevcut Online Retail II regresyonu ve isteğe bağlı arayüz. |
| Büyük veri ve kurulum | Açık | Önce sentetik uçtan uca, sonra doğrulanmış gerçek Iowa örneği. |
| Final teslim ve devir | Açık | Belgeler ve görsel materyaller ayrı klasörde. [Açık kararlar](docs/finalization/DECISIONS.md) |

## Bilimsel sınırlar

2018, 2024 ve 2025 Ocak–Ağustos görülmüş dönemlerdir. 2025 Eylül–Aralık karantinada kalır. Orijinal 60 sayfalık araştırma PDF’si, mühürler, model dosyaları ve veri arşivleri önceki yerlerinde korunur.

## Devir

- Çalışma dalı: `feature/final-project-integration`.
- Uygulama sırası: orijinal gereksinimler, Iowa veri akışı, model ve tahmin kaydı, dashboard, entegrasyon testleri, son teslim belgeleri.
- Push ve merge bekler. Uygulama kapsamı kararları [ayrı kayıtta](docs/finalization/DECISIONS.md).
