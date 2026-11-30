# RAD ve SDD izlenebilirlik tablosu

Bu kayıt, ürün ve müşteri cirosu için %25 WAPE araştırmasının başlangıç denetimidir. RAD v1.1 (12 Ekim 2026, 28 sayfa), SDD v1.1 (30 Ekim 2026, 19 sayfa), SDD’nin 12 PlantUML çizimi, RAD’ın UML çizimleri ve gezinilebilir arayüz örnekleri incelendi. Kaynak PDF’lerin SHA-256 değerleri sırasıyla `819c98a8f7ae6aaf74ec23bda930121c425a67e2fbe6bfcb4ebe8022d7275730` ve `b0f514f758af82bcd3c18c40b9acbddae83aeb83634e4d1d46877f745fcddf5d`. Değişiklikler bu denetim kaydında ve araştırma kodunda izlenir.

Tablodaki T01–T12 bağlantıları SDD §4.6 ve [önceki kabul kayıtlarına](test-register.json) dayanır. Çalıştırılan yeni kontroller ayrıca kaydedilir. Kod varlığı, tek başına kabul testi sonucu sayılmaz.

| RAD gereksinimi ve akış | SDD tasarımı | Uygulama ve kabul kanıtı | Denetim sonucu |
| --- | --- | --- | --- |
| FR-01/02/03, SC-01/02, UC-01/02 | §3.2.3, §3.4, §4.1, Şekil 4/8, T01/02 | [CSV doğrulama ve tek işlem](../../backend/app/dataset_import.py), [kaynak anahtarı](../../backend/app/migrations/001_dataset.sql), [aktarım testleri](../../backend/tests/test_dataset_import.py), [F03](F03.md) | Satır hataları ve reddedilen dosyada sıfır satış; tekrar aktarım, eşzamanlı çakışma ve rollback testleri mevcut. |
| FR-04/05, UC-03 | §3.2.1/3, §4, §4.4, T03/09 | [Aylık seriler](../../backend/app/monthly_sales.py), [desen özeti](../../backend/app/monthly_analysis.py), [aylık testler](../../backend/tests/test_monthly_sales.py), [F04](F04.md) | Dört düzeyli filtre, kısmi ay ve gerekli geçmiş yokken mevsimsellik uyarısı. |
| FR-06, SC-03 | §3.2.3/4, §4.4/5, Şekil 4/5, T04 | [Veri kökeni](F02.md), [cutoff ve geçmiş](../../backend/app/model_series.py), [pooled özellik testleri](../../backend/tests/test_pooled_features.py) | Tam ay ve cutoff kuralları mevcut. Yeni adaylarda her cutoff için özellik, kohort ve tahmin değişmezliği tekrar ölçülecek. |
| FR-07/08, SC-03/04, UC-04 | §3.2.4, §4.5, Şekil 5, T04/05 | [Deney v1](../contracts/experiment-v1.json), [pooled deney](../../backend/app/pooled_experiment.py), [F09](F09.md) | Naive ve seasonal naive korunuyor. XGBoost aynı gözlemlerde doğrulandı, üç isimli kapsamda eşikleri geçemedi. Canlı referans iş akışı kilitli baseline’ı kullanıyor. |
| FR-09/10, SC-05, UC-05 | §3.2.4, §4.4.2, Şekil 12, T06 | [Mali yıl ve model eşleme](../../backend/app/forecast_jobs.py), [forecast iş testleri](../../backend/tests/test_forecast_jobs.py), [F07](F07.md) | Şirketin 12 aylık ciro tahmini ile gerektiğinde aradaki ayların üretimi mevcut. Miktar geçmişi destekleniyor, miktar tahmini SDD’nin isteğe bağlı hedefi. |
| FR-11/12/13, SC-05, UC-06/07/08 | §3.4, §4.4.2, §4.5, T03/06/09 | [Uygunluk](../../backend/app/monthly_sales.py), [dört kapsam](F08.md), [gerçek API tarayıcı senaryoları](../../frontend/tests/company-flow.spec.ts) | Ülke, ürün ve müşteri için gerçek kimlik ve geçmiş uygunluğu aranıyor. Ülke coğrafi vekil. Üç tahmin düzeyi bağımsız kullanılıyor. |
| FR-14/15, SC-06, UC-05–09 | §3.4/6, §4.1/7, Şekil 9–12, T06–08 | [API](../../backend/app/main.py), [model ve forecast tabloları](../../backend/app/migrations/002_model_runs.sql), [kuyruk](../../backend/app/run_queue.py), [API sözleşmesi](../contracts/api-v1.md), [F06](F06.md) | Uygun dataset/model/kapsam ve benzersiz hedef ayları, atomik tamamlanma, salt okuma ve kaynak izleri. |
| FR-16/17, SC-07, UC-10/11 | §3.2.1, §4.1/5, Şekil 2, T05/09 | [Sayfalar](../../frontend/src/routes/CompanyPages.tsx), [değerlendirme](../../frontend/src/routes/Evaluation.tsx), [F10](F10.md), [F09 metrikleri](../../backend/app/f09-evaluation.json) | Gerçekleşen/tahmin ayrımı, kaynak kimliği ve filtreler mevcut. Sıfır actual varsa MAPE gerekçeli null. |
| FR-18, SC-08 | §3.3, §4.6, T01–12 | [Kurulum](../../README.md), [Compose](../../compose.yaml), [test kaydı](test-register.json), [F12](F12.md) | Önceki otomatik test ve geri yükleme kanıtı var. Ekip üyesiyle temiz kurulum provası önceki kayıtta açık. |
| FR-19/20 | §1.2, §3.5 | [Kapsam](../../README.md) | Giriş rolleri ve zamanlanmış yeniden eğitim isteğe bağlı olarak ertelenmiş. |
| NFR-01 | §1.2, §3.2.1, T09 | [Gezinme](../../frontend/src/routes/AppRoutes.tsx), [UI testleri](../../frontend/tests), [F10](F10.md) | Ana akışların, hata durumlarının ve klavye kullanımının tarayıcı senaryoları mevcut. |
| NFR-02 | §3.4/6/7, T01/02/07 | [Aktarım testleri](../../backend/tests/test_dataset_import.py), [yarış ve atomiklik](../../backend/tests/test_run_queue.py) | Benzersiz anahtar, atomik yazım ve lease kuralları kodda ve testte mevcut. |
| NFR-03 | §1.2, §3.3/6, T10 | [İndeksler](../../backend/app/migrations/002_model_runs.sql), [F11](F11.md) | Arşivlenmiş yerel ölçüm 10 ısınma, 100 istek, p95 33,92 ms. Güncel değişiklikle ölçüm yenilenene dek tarihsel kanıt. |
| NFR-04/05/08/12 | §3.1–3.3, Şekil 1/7, T12 | [Bağımlılıklar](../../backend/pyproject.toml), [Compose](../../compose.yaml), [F12](F12.md) | Modüler API, worker, React, PostgreSQL ve model dosyaları. Compose geri yükleme önceki ortamda doğrulanmış. |
| NFR-06 | §3.2.2, §4.1, Şekil 3 | [API](../../backend/app/main.py), [API sözleşmesi](../contracts/api-v1.md) | Sürümlü REST ve OpenAPI; sınırlar, multipart aktarım ve kararlı hata kodları. |
| NFR-07/09 | §3.5, §4.4, T11 | [Localhost sınırı](../../compose.yaml), [veri kökeni ve lisans](F02.md), [log ve aktarım sınırları](F11.md) | Kontrollü demo erişimi ve CC BY 4.0 kaydı. Veritabanı izinleri demo yapılandırmasına bağlı. |
| NFR-10 | §4.4/5, T04/05 | [V1 dönemleri](../contracts/experiment-v1.json), [yeni deney kapıları](../decisions/D01-evaluation-policy.md), [F09](F09.md) | Resmî v1 doğrulama Aralık 2010–Mayıs 2011, kilitli test Haziran–Kasım 2011. Aynı tarihlerde yeni model denemesi keşif niteliğinde. |
| NFR-11 | §3.4/6, §4.7, Şekil 8/9/11/12, T06–08 | [Tablolar](../../backend/app/migrations), [artifact checksum](../../backend/app/forecast_jobs.py), [F12](F12.md) | Dataset, fit aralığı, model sürümü, çalışma ve 12 hedef ayı izlenebilir. |

## Deney ve teslim sınırı

- V1 deneyinin seçim, test ve demo pencereleri sabit. Şekil 10 ve 12’nin Pending → Processing → Completed/Failed sözleşmesi ile API/DB model sürümü akışı mevcut kodda korunur.
- Araştırma, aynı 2.403 ürün ve 395 müşteri serisinde pozitif brüt GBP cirosunu, ortak origin’i ve tam ayları kullanır. Sabit 6/12 ay ve her ay güncellenen bir adım sonuçları ayrı gösterilir. Aynı tahmin satırlarında WAPE, MAE, RMSE, toplam bias ve kapsama raporlanır.
- Yeni aday sınaması bu veride geriye dönüktür. Raporlanmış kohortta daha önce görülen dönemler, yeni bağımsız test için kullanılamaz. SDD §4.5 daha uzun veriyle 12 aylık doğrulama ve bağımsız test için bir örnek düzen veriyor. [V2 dönem kaydı](../contracts/seen-periods-v2.json)
- Teslim PDF’sinin 2. sayfasında ülke test RMSE’si £6.256,58 yazıyor. F09 ve değerlendirme API’sindeki kaynak özetinde £15.256,58 yer alıyor. Ürün/müşteri test satırlarında bu fark görülmedi. Kaynak ayrımı kayda alındı. [Teslim raporu](../delivery/rapor.pdf) · [F09](F09.md) · [API özeti](../../backend/app/f09-evaluation.json)

## 29 Kasım 2026 doğrulaması

- PostgreSQL 16.16 üzerinde 139 backend testi geçti. Bu koşuda aktarım, şema geçişleri, kuyruk, atomik tamamlama, dört kapsam, bağımsız test kilidi ve yeni cutoff kontrolleri çalıştı. Veritabanı kaynağa özel yerel test örneğiydi. Backend Ruff kontrolü ve yeni dosyaların biçim kontrolü geçti.
- FastAPI, worker ve React ile Chrome’da dokuz Playwright testi geçti. Canlı API testi UC-01–UC-11’i yürüttü. TypeScript ve Vite üretim derlemesi ve altı Node sözleşme testi geçti.
- İlk koşuda üç mevcut test Windows’un uzun geçici yol sınırına takıldı. Kısa geçici dizine geçince tüm testler çalıştı. Canlı arayüz koşusu, kilitli Uvicorn ve Click kurulduktan sonra tamamlandı.
- Teslim kontrolü `641bc67` commit’inde demo kaynak revizyonu ile mevcut çalışma zamanı dosyaları farklı olduğu için başarısız. Kontrol commit’leri karşılaştırıyor. Bu çalışmadaki yeni dosyalar henüz commit edilmedi. T10 performansı ve T12 Compose yedek geri yüklemesi bu yerel test koşusunda tekrarlanmadı. [Teslim kontrolü](../../scripts/check-release.mjs) · [Mevcut demo manifesti](f12-demo-manifest.json)
- Çevrimdışı deney, test kohortunu ve uygulama yükleme, model seçimi, tahmin oluşturma, işleme ve saklama sözleşmelerini koruyor. Ürün ve müşteri sonuçları ile veri sızıntısı deneyi ayrıca kaydedildi. [Deney sonuçları](pooled-absolute-revenue.md)

## 30 Kasım 2026 dört kapsam denetimi

- FR-04/06/07 ve NFR-10 için 1.041.670 satırdan bağımsız dört kapsam aylık toplama, v1 kapsam sabitliği, F09 hata yeniden üretimi ve 1–12. adım metrikleri doğrulandı. Ülke test RMSE yazımı teknik raporda £15.256,58 olarak düzeltildi. Aralık 2010 kaynak örtüşmesi ayrı duyarlılık hesabına alındı. [Dört kapsam araştırma raporu](four-scope-research-report.md) · [Teknik rapor](../FINAL_REPORT.md)
- FR-01–18 ile NFR-01/02/04/06/10/11 için PostgreSQL 16.16 üzerinde 161 backend ve canlı uygulamada 9 Chrome testi geçti. T01–T09 kapsamına ait güncel kanıt, regresyon ve tek seferlik dış test ayrıntıları araştırma raporunda. [Kabul kaydı](test-register.json) · [E2E senaryoları](../../frontend/tests/company-flow.spec.ts)
- NFR-03 ve T10 için tam UCI aktarımında DB ve API sayımları eşleşti. 100 ölçülen HTTP isteğinde p95 79,46 ms, hata veya içerik farkı sıfır. T12’nin yerel PostgreSQL karşılığında ayrı DB’ye geri yüklenen dört kayıt ve yeniden üretilen 12’şer nokta aynı kaldı. Compose yürütümü önceki T12 kaydında. [Performans ve geri yükleme](four-scope-research-report.md#uyum-değişiklikler-ve-tekrar-üretim)

## İkinci aşama kanıtı

- FR-04/06/07 ve NFR-10 için ham işlem saati ve satır çokluğuyla kaynak örtüşmesi doğrulandı. Canonical v2 taslağı yalnız araştırma için ayrı tutuluyor. Donmuş kohortta yeni sipariş, fiyat ve miktar deneyleri ile dört kapsamın adım ve kümülatif metrikleri raporlandı. [İkinci aşama sonuçları](phase2-strategic-results.md)
- FR-18, NFR-04 ve T12 için Git kaynak revizyonu sabitlenerek Windows, PostgreSQL, FastAPI, worker ve Chrome doğrulandı. Dört kapsamdan elde edilen yerel yedek geri yüklenip karşılaştırıldı. Güncel Compose kanıtı ayrı. [Yerel yayın manifesti](f12-native-demo-manifest.json)
- F09 ülke test RMSE’si için orijinal PDF’ye uygulanacak düzeltme ayrı ek olarak hazırlandı. [Düzeltme eki](delivery-country-rmse-erratum.md)
