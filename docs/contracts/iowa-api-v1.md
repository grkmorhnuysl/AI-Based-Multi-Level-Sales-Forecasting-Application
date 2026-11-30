# İsteğe bağlı Iowa API v1

Varsayılan GET `/api/v1/dataset-profiles` Online Retail II GBP profilini listeler. `ENABLE_IOWA=1` olduğunda `iowa-class-e` USD ve county FIPS profili görünür. Iowa uçları `/api/v1/iowa` altında.

| İşlem | Yol | Sözleşme |
| --- | --- | --- |
| Veri aktarımı | POST /datasets/import?name=…&version=…&sha256=… | Raw UTF-8 CSV veya ZIP. Beklenen hash isteğe bağlı. 201, 409 tekrar, 413 sınır, 422 veri/karantina. |
| Dataset listesi | GET /datasets | Profil, SHA-256, sürüm, tarih sınırı ve kabul sayıları. |
| Geçmiş ve kimlik | GET /datasets/{id}/history veya /entities | `scope`, `entity`, ay başlangıçları ve `q`/offset. Ciro USD. |
| Haricî snapshot | POST /external-snapshots | Seri, kaynak, sürüm, coğrafya, yayın ve isteğe bağlı revizyon tarihi, aylık gözlemler. Kanonik JSON SHA-256 saklanır. |
| Kuyruğa eğitim | POST /training-runs | `dataset_id`, `scope`, `origin` ayın ilk günü, `method` naive/seasonal_naive/phase5. 202. |
| Eğitim durumu | GET /training-runs/{id} | Pending, Processing, Completed veya Failed. Tamamlanınca gerçek model, sürüm, kesim, hash, metrik ve fallback. |
| Kaydet | POST /forecast-runs | `model_id`, şirket dışı `entity`, 1–12 arasında `horizon`. 201. |
| Oku | GET /forecast-runs/{id} veya GET /forecast-runs?dataset_id=… | Temel forecast, model ve veri hash’i, USD, sabit origin ve aralıklar. |
| Senaryo | GET/POST /forecast-runs/{id}/scenarios | Beş preset veya custom. Talep ve fiyat değişimi, ilçe FIPS ve adım listesi. Ayrı saklanır. |

Yanıtların hata bölümü mevcut uygulama biçimini kullanır. WAPE, MAE, RMSE ve bias geliştirme pencerelerinden gelir. Kapsama geçmiş pozitif şirket cirosuna göre hesaplanır. Iowa tutarları USD ve coğrafyası Iowa ilçe FIPS kodudur.

Eğitim isteği aynı veri kümesi, kapsam, başlangıç ve yöntemle tekrarlandığında mevcut iş kimliğini döndürür. CPI snapshot’ını ilk eğitim isteğinden önce kaydedin. Yeni başlangıç veya veri sürümü, geçmiş tahmini koruyarak yeni eğitim çalışmasını açar.
