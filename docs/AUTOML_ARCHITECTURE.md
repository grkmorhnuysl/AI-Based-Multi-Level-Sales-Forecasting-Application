# AutoML v1 mimarisi

Bu sürüm, seçilen tek serinin gelecek 12 aylık pozitif satış cirosunu GBP olarak tahmin eder. Şirket, ülke, ürün ve müşteri ayrı kararlardır. Bir ürünün başarısını bütün kataloğa genellemez. Klasik eğitim ve F09 bağımsız olarak çalışır.

## Veriden karara

1. FastAPI bir CSV ve metadata JSON alır. Satır doğrulaması, dosya özeti ve değişmez veri sürümü mevcut içe aktarma katmanında kalır. Aynı kanonik SHA-256 ikinci bir veri sürümü oluşturmaz. Başarılı yüklemede arka plan görevi ürün, müşteri ve ülke sayıları, eksik kimlikler, farklı birim fiyat görülen ürünler ve kapsamı PostgreSQL'de önbelleğe alır. Profil hazır değilse ilk sorgu hesaplar.
2. React'te satış geçmişi açıldığında veri kalitesi ve eşleştirilebilir eski tahminler sorgulanır. Eğitim ekranı seçilen seri için uygunluk raporunu alır. Sıfır oranı, pozitif aylar arası ortalama süre göstergesi ADI, pozitif tutarların CV²'si, son satıştan beri geçen süre, doğrusal eğim, 12 ay gecikmeli korelasyon ve oynaklık gösterilir. Sıfır satış ile gözlenmemiş ay ayrı tutulur. Medyandan 4,4478 medyan mutlak sapmadan fazla uzak aylar işaretlenir. Medyan mutlak sapma sıfırsa bu kural aykırı değer işaretlemez. Üç aylık hareketsizlik inceleme uyarısıdır. Ürünün kesin satıştan kalktığı anlamına gelmez.
3. Kullanıcı eğitimi başlatır. Kuyruk kimliği veri sürümü, kapsam, seri, kod özetleri, parametre ve politikaya bağlıdır. Worker her adayın sonucunu bağımsız kaydeder. Aynı hedef dönemleri kullanan modeller karşılaştırılır. [Seçim politikası](AUTOML_SELECTION_POLICY.md) ve [model envanteri](AUTOML_MODEL_REGISTRY.md) kararın sınırlarını açıklar.
4. Seçim kilitlenir. Uygun uzunlukta geçmiş varsa ayrılan son blokta yalnız seçilmiş yöntem kontrol edilir. Ardından yöntem son kesintisiz geçmişin tamamına uygulanır. Sabit başlangıçlı 12 değer JSON biçiminde kaydedilir, tekrar okunur ve doğrulanır. Model kaydı, değerlendirme satırları, etkinlik değişikliği ve tahmin işi aynı veritabanı işlemiyle yayımlanır. Tahmin işi ayrıca dosya özetini kontrol eder.
5. Kayıtlı tahminler değişmez. Yeni sürüm geldiğinde aynı kaynak kimliğiyle eşleşen eski tahminlere ait kapalı aylar izlenir. Yeniden eğitim kullanıcı kararıyla yeni veri sürümünde başlar.

## Uygulama sınırları

| İşlev | Uygulama |
|---|---|
| Veri kalitesi ve takip | [automl_monitor.py](../backend/app/automl_monitor.py), [DatasetQuality.tsx](../frontend/src/DatasetQuality.tsx) |
| Karar ve adaylar | [automl.py](../backend/app/automl.py), [automl_estimators.py](../backend/app/automl_estimators.py) |
| Kayıt ve sürüm yönetimi | [automl_store.py](../backend/app/automl_store.py), [007_automl.sql](../backend/app/migrations/007_automl.sql) |
| Kuyruk ve tahmin | [forecast_jobs.py](../backend/app/forecast_jobs.py), [run_queue.py](../backend/app/run_queue.py) |
| Görselleştirme | [AutoML.tsx](../frontend/src/routes/AutoML.tsx), [Forecast.tsx](../frontend/src/routes/Forecast.tsx), [Training.tsx](../frontend/src/routes/Training.tsx), [SalesData.tsx](../frontend/src/routes/SalesData.tsx) |

## Bilimsel dayanak

[GIFT-Eval](https://arxiv.org/abs/2410.10393) farklı frekans, ufuk ve alanlarda istatistiksel, derin öğrenme ve temel modelleri karşılaştırır. [Kohyarnejadfard ve Reavie, 2026 ön baskısı](https://arxiv.org/abs/2612.08361) perakendede işlem maliyetini, eğitim verisiyle örtüşmeyi ve zaman sıralı değerlendirmeyi birlikte inceler. Bu çalışmalardan buradaki veri için bir kazanan çıkarmıyoruz. Deney düzeni, ölçülen maliyet ve erişilebilir özellikler model ailesinden önce gelir. Bu projenin önceki kaynakları [ASTRA literatüründe](ASTRA_LITERATURE.md) kayıtlıdır.
