# Teknik mimari

Tarayıcıda React 19 ve TypeScript, sunucuda Python 3.12 ve FastAPI çalışır. Vite geliştirmede /api isteklerini yönlendirir. Compose web profili derlenmiş arayüzü sunar. [Başlangıç](../frontend/src/main.tsx) → [yollar](../frontend/src/routes/AppRoutes.tsx) → [istemci](../frontend/src/api.ts).

```mermaid
flowchart TD
  UI["React sayfaları"] --> HTTP["FastAPI"]
  HTTP --> Auth["SQLite oturumları"]
  HTTP --> Sim["Sentetik önizleme"]
  HTTP --> DB["PostgreSQL satışlar ve işler"]
  DB --> Worker["Worker"]
  Worker --> Train["Klasik deney veya AutoML"]
  Train --> Files["Model dosyaları"]
  Files --> Predict["Tahmin"]
  Predict --> DB
```

| Sınır | Giriş | Sorumluluk |
|---|---|---|
| HTTP | [main.py](../backend/app/main.py) | Oturum, istek kimliği, doğrulama ve yanıt |
| Veri | [dataset_import.py](../backend/app/dataset_import.py) | CSV, üst veri ve tekrar kontrolü |
| Eğitim | [training.py](../backend/app/training.py) | Klasik veya AutoML işini başlatma |
| Çalıştırma | [worker.py](../backend/app/worker.py) | İş alma, kira yenileme, tamamlama |
| Model | [automl.py](../backend/app/automl.py) | Uygunluk, doğrulama, seçim, yeniden eğitim |
| Kalıcı kayıt | [automl_store.py](../backend/app/automl_store.py) | Profil, etkin sürüm ve kontrol noktaları |
| Şema | [migrate.py](../backend/app/migrate.py) | Numaralı PostgreSQL geçişleri |

Web isteği ile eğitim farklı süreçlerde yürür. API uzun işlemin kimliğini döndürür. Worker aynı veritabanındaki bekleyen işleri alır. Model dosyalarının bulunduğu alan API ve worker tarafından erişilebilir olmalıdır. Oturumlar ayrı SQLite dosyasındadır.

[Deney dizini](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/research/README.md) ve scripts içindeki karşılaştırmalar ayrı çalışır. Bir deneyin raporda görünmesi kullanıcıya açılmış bir yöntem olduğunu göstermez. Canlı adayların kaynağı [NAMES ve inspect_series](../backend/app/automl.py) listesidir.
