# Gereksinim izlenebilirliği

Kimlikler özgün RAD §3 işlevsel ve işlevsel olmayan gereksinimlerinden, T kimlikleri SDD test planından alınmıştır. Üniversitenin mevcut RAD, SDD ve UML belgeleri geçerlidir. Bu matris finalizasyon dalındaki karşılıkları ve doğrulama sınırlarını kaydeder.

## İşlevsel gereksinimler

| RAD | Gereksinim | Kod, API ve kalıcılık | Kanıt | Durum |
| --- | --- | --- | --- | --- |
| FR-01 | Tarihsel veri yükle | `UploadPage`, yükleme API’si, `dataset` | T01, tarayıcı UC-01 | Doğrulandı |
| FR-02 | Alan ve satır doğrula | `data_normalization`, yükleme doğrulaması | T02, sözleşme fixture’ları | Doğrulandı |
| FR-03 | Kabul edilen tarih ve boyutları kalıcı sakla | `data_normalization`, işlem tabloları | T01/T02, backend regresyonu | Doğrulandı |
| FR-04 | Aylık satış geçmişi | `CompanyHistory`, geçmiş API’si, aylık gelire toplama | T03, UC gezinmesi | Doğrulandı |
| FR-05 | Trend ve mevsimsellik incele | `CompanyPages.tsx`, gerçek geçmiş API’sinden iki üç aylık ortalama ve aylara göre tarihsel ortalama | T03/T09, Chrome’da trend metni ve 12 aylık mevsimsellik tablosu | Doğrulandı |
| FR-06 | Zaman sıralı toplulaştırma, takvim, lag ve rolling özellikler | Özellik hazırlama ve eğitim penceresi, `training_run` | T03/T04, kronoloji ve sızıntı testleri | Doğrulandı |
| FR-07 | Baseline ve gelişmiş model eğit | Naive/seasonal naive ve XGBoost, eğitim API/worker ve model kayıtları | T04/T05, eğitim regresyonu | Doğrulandı |
| FR-08 | Adayları zaman sıralı bölmelerde ölç ve karşılaştır | Değerlendirme API’si, `evaluation`, XGBoost ve baseline | T04/T05, sızıntı ve metrik testleri | Doğrulandı |
| FR-09 | Sonraki mali yıl için aylık tahmin üret | Tahmin API/worker ve `forecast_run` | T06, ufuk ve tam yıl testleri | Doğrulandı |
| FR-10 | Şirket tahmini | Şirket kapsamı, model ve tahmin kayıtları | T06, canlı UC | Doğrulandı |
| FR-11 | Bilinen bölge/ülke tahmini | Online Retail II ülke kırılımı, seri kimliği | T06, API kapsam testleri | Doğrulandı |
| FR-12 | Bilinen ürün tahmini | Ürün kapsamı, SKU, model ve tahmin kayıtları | T06, API kapsam testleri | Doğrulandı |
| FR-13 | Bilinen müşteri tahmini | Müşteri kapsamı, seri kimliği ve tahmin kayıtları | T06, API kapsam testleri | Doğrulandı |
| FR-14 | Tahmin tarihini, kapsamını ve model referansını sakla | `forecast_run`, tahmin noktaları ve model kaydı | T06/T08, yeniden okuma testi | Doğrulandı |
| FR-15 | Tahmin üretme, okuma ve geçmiş API’leri | React tahmin/geçmiş istekleri, API ve `forecast_run` | T06/T08, canlı UC | Doğrulandı |
| FR-16 | Grafik, KPI, filtre, tarih ve kapsam göster | React geçmiş, tahmin, değerlendirme ekranları ve API | T08/T09, canlı UC ve klavye | Doğrulandı |
| FR-17 | Modeller, değerlendirme metrikleri ve sürüm bilgisi | Eğitim/model kayıtları ve değerlendirme API’si | T04/T05, değerlendirme ekranı | Doğrulandı |
| FR-18 | Tekrarlanabilir kurulum, API belgesi ve otomatik test | README, TEAM_GUIDE, API sözleşmeleri ve final kılavuzları | T09, native kurulum, T12 geçmiş kaydı | Doğrulandı |
| FR-19 | Kullanıcı rolleri | Akademik kapsam kararı | RAD isteğe bağlı madde | Onay bekleyen opsiyon |
| FR-20 | Yeni satışlarla hata izleme ve zamanlanmış yeniden eğitim | İsteğe bağlı kapsam kararı, bugünkü worker açık iş kuyruğunu işler | RAD isteğe bağlı madde | Onay bekleyen opsiyon |

## İşlevsel olmayan gereksinimler

| RAD | Gereksinim | Kod ve kanıt | Durum |
| --- | --- | --- | --- |
| NFR-01 | Kullanılabilirlik | React menüleri ve hata durumları, T09, klavye ve dar ekran testi | Doğrulandı |
| NFR-02 | Veri bütünlüğü | PostgreSQL kısıtları, aktarım doğrulaması, T02 | Doğrulandı |
| NFR-03 | Tepki süresi | T10 ve F11 tarihsel ölçümleri, yeni yerel Iowa ölçümü ayrı raporda | Ölçüldü, ortam kapsamıyla |
| NFR-04 | Modülerlik | API, worker, migrasyonlar, model, React ve sözleşme dizinleri | Doğrulandı |
| NFR-05 | Teknoloji yığını | React, FastAPI, PostgreSQL 16 ve kilit dosyaları | Doğrulandı |
| NFR-06 | API sürümleme | Sürüm 1 rotaları ve sözleşme testleri | Doğrulandı |
| NFR-07 | Veri gizliliği | T11, `.env`/ham veri dışlama, id ve toplu metrikler | Yerel teslim kapsamında doğrulandı |
| NFR-08 | Tekrarlanabilir paketleme | F12 geçmiş kaydı, native kurulum, iki Compose dosyası | Final Compose çalıştırması bekliyor |
| NFR-09 | Veri kaynağı ve kullanım izni | [Veri manifesti](DATASET-MANIFEST.md) ve veri kaynağı sözleşmesi | Belgelendi |
| NFR-10 | Zaman tutarlılığı | Zaman sıralı eğitim ve bilinirlik kontrolleri, backend testleri | Doğrulandı |
| NFR-11 | Model şeffaflığı | Model türü, kapsam, veri kökeni, tarih ve değerlendirme metrikleri | Doğrulandı |
| NFR-12 | Masaüstü taşınabilirliği | Windows native ayrı kurulum, göreli yollar ve Bash komutları | Windows doğrulandı, Linux koşusu bekliyor |

SDD, UML ve API ayrıntıları [SDD taslağında](SDD-DRAFT.md) yer alır. Araştırma uzantısının çalışma ve performans kanıtları [test raporunda](TEST-REPORT.md) ve [performans raporunda](PERFORMANCE-REPORT.md) paylaşılır.
