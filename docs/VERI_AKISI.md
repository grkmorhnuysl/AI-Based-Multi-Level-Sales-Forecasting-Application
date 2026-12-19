# Kullanıcı işleminden tahmine

```mermaid
flowchart TD
  Login["Gate ve oturum"] --> Choice{"Kaynak"}
  Choice --> Ready["Hazır veri"]
  Choice --> File["CSV ve metadata"]
  Choice --> Lab["Senaryo üretimi"]
  Lab --> Preview["Son yıl karşılaştırması"]
  Preview -->|Kaydet| File
  Ready --> Check{"Özet kayıtlı mı?"}
  Check -->|Evet| Dataset["dataset_id"]
  Check -->|Hayır| Import["Doğrula ve kaydet"]
  File --> Import
  Import --> Dataset
  Dataset --> History["Kapsam ve aylık geçmiş"]
```

1. **Giriş** — Gate, /auth/session sonucunu bekler. accounts.enter oturumu açar. main.require_session korumalı uçları her istekte denetler.
2. **Veri** — Hazır veri için CSV ve açıklama dosyası birlikte aranır. Kullanıcı CSV yüklerse import_csv devreye girer. Simülasyonda generate aynı tohumla aynı sırada çekiliş yapar. Önizlemede son 12 ay gizlenir, kayıtta bütün aylar gönderilir.
3. **Seri** — Şirket, ülke, müşteri veya ürün seçimi SQL toplamını belirler. Satış olmayan tam ay ile kapsamı bilinmeyen ay farklıdır. AutoML en yeni kesintisiz aylardan ilerler.
4. **Eğitim** — Training ekranı POST /training-runs gönderir. Şema eğitim hedefini revenue ile sınırlar. Adet geçmişi ve simülasyonun adet karşılaştırması ayrıca mevcuttur. mode yoksa klasik yol, varsa AutoML devrededir.
5. **Seçim** — Worker kesitleri yeniden eğitir. rank_candidates hem ham birinciyi hem öneriyi verir. run son tercihi belirler. train_automl ara sonuçları ve dosyayı saklar. Manuel deneyin etkinleştirilmesi ayrı karardır.
6. **Tahmin** — forecast_jobs.forecast dosyayı doğrular. complete_forecast sonuç noktalarıyla iş durumunu birlikte yazar. ForecastPage iş kimliğinden sonucu, MonthExplorer seçili ayın değerlerini okur. Arşivde aynı run_id yeniden açılır.
7. **İzleme** — Gerçekleşen aylar geldikçe monitor uçları kayıtlı sonucu gözlemle eşler. Ay içi ciro ekranı ise yüklenen başlangıç planı ve kısmi ay satışlarını kullanır.

[Satır bağlantıları](../KOD_REHBERI.md) · [İstek gövdeleri](API_REHBERI.md)
