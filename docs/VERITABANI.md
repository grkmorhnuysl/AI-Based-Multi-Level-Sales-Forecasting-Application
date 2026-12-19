# Kalıcı veri

[accounts.py](../backend/app/accounts.py) ACCOUNT_DB ile seçilen SQLite dosyasını açar. accounts e-posta, tuz ve parola özeti tutar. sessions belirteç özeti, e-posta ve son geçerlilik zamanını tutar. Çerez 86.400 saniye geçerlidir. Demo hesapları kodda tanımlıdır. Bu yapı tek başına satış verisinin kullanıcı bazında ayrıldığını garanti etmez.

## PostgreSQL ilişkileri

```mermaid
flowchart TD
  D["dataset"] --> S["sale"]
  D --> P["automl_profile"]
  D --> T["training_run"]
  T --> M["model_version"]
  M --> E["evaluation"]
  M --> F["forecast_run"]
  F --> A["forecast_point"]
```

| Tablo | Ne saklanır? | Nerede kullanılır? |
|---|---|---|
| dataset, sale | Veri kimliği, içerik özeti, kapsam ve satış satırları | İçe aktarma, aylık toplama |
| import_attempt | Başarı veya ret bilgisi | Yükleme hatasını izleme |
| import_idempotency_key | Tekrarlanan yükleme anahtarı | Aynı isteğin yeniden işlenmesini denetleme |
| training_run | İş durumu, ilerleme ve aday kontrol noktaları | Worker ve API durum sorgusu |
| model_version | Model kimliği, yöntem, dosya yolu, özet ve etkinlik | Eğitim, geri dönüş ve tahmin |
| evaluation | Modele bağlı ölçümler | Değerlendirme sayfası |
| forecast_run, forecast_point | Model ve dönem bilgisi, hedef ay başına değer | Arşiv ve grafik |
| automl_profile | Veri setinin hesaplanan özeti | Tekrarlayan profil maliyetini azaltma |
| schema_migration | Uygulanmış geçişler | Başlangıçta yeniden uygulamayı önleme |

[SQL dosyaları](../backend/app/migrations) 001–007 sırasıyla veri, model işleri, tekrarlı istek, iş kiraları, varlıklar, bitiş zamanı ve AutoML alanlarını ekler. [Kuyruk](../backend/app/run_queue.py) güncel iş sahipliğini kontrol eder. [Model yükleme](../backend/app/forecast_jobs.py) dosyayı ve özetini denetler. Yedekleme için PostgreSQL, SQLite ve model dosyalarını birlikte değerlendirin. Ayrı Compose projesi varsayılan olarak ayrı volume kullanabilir.
