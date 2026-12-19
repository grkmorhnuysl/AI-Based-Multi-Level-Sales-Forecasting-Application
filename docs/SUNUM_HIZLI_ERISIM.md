# Jüri provası

[Kaynak dizini](../KOD_REHBERI.md) içinde terimi arayın. Aşağıdaki sorularda önce ilgili satırı gösterin, sonra girdiyi, kararı ve çıktıyı anlatın.

| Özellik | Kaynak | Sembol | Görev |
|---|---|---|---|
| Kimlik | [accounts.py L64](../backend/app/accounts.py#L64) | `enter` | Hesap oluşturur veya parolayı denetler |
| Doğrulama | [canonical_csv.py L81](../backend/app/canonical_csv.py#L81) | `validate_canonical_csv` | Satır ve alan kurallarını uygular |
| Kaydetme | [dataset_import.py L144](../backend/app/dataset_import.py#L144) | `_insert_snapshot` | Veri kümesiyle satışları yazar |
| Üretici | [synthetic.py L32](../backend/app/synthetic.py#L32) | `generate` | Tohum, büyüme ve kampanyadan satış üretir |
| Simülasyon | [synthetic.py L93](../backend/app/synthetic.py#L93) | `compare` | Son yılı ayırıp on yöntemi karşılaştırır |
| Toplama | [monthly_sales.py L72](../backend/app/monthly_sales.py#L72) | `_aggregate` | Kapsam ve hedefe göre SQL toplamı alır |
| Parametre | [AutoML.tsx L46](../frontend/src/routes/AutoML.tsx#L46) | `trainingOptions` | Seçimi eğitim isteğine dönüştürür |
| Profil | [automl.py L133](../backend/app/automl.py#L133) | `inspect_series` | Uygun adayları belirler |
| Bölme | [automl.py L125](../backend/app/automl.py#L125) | `_cuts` | Yıllık doğrulama başlangıçlarını seçer |
| Backtesting | [automl.py L248](../backend/app/automl.py#L248) | `_evaluate` | Her başlangıçta yeniden eğitir ve ölçer |
| MAE | [baselines.py L79](../backend/app/baselines.py#L79) | `metrics` | Ay bazında mutlak ve karesel hatalar |
| Eleme | [automl.py L307](../backend/app/automl.py#L307) | `_gate` | Terfi koşullarını denetler |
| Sıralama | [automl.py L343](../backend/app/automl.py#L343) | `rank_candidates` | Ham birinciyi ve öneriyi ayırır |
| Yöntemler | [automl_estimators.py L86](../backend/app/automl_estimators.py#L86) | `estimate` | Naive, mevsimsel, ortalamalar, drift ve takvim |
| Ensemble | [automl_estimators.py L50](../backend/app/automl_estimators.py#L50) | `_nested` | İç yıllardaki hatadan ağırlık üretir |
| Sürüm | [automl_store.py L297](../backend/app/automl_store.py#L297) | `train_automl` | Kontrol noktalarını ve sürümü kaydeder |
| Açıklama | [ModelMethodGuide.tsx L224](../frontend/src/routes/ModelMethodGuide.tsx#L224) | `evaluateModelGuide` | Yönteme özel uygunluk değerlendirmesi |
| Hesaplama | [forecast_jobs.py L451](../backend/app/forecast_jobs.py#L451) | `forecast` | Kayıtlı modeli tahmin için açar |
| Sonuç | [run_queue.py L126](../backend/app/run_queue.py#L126) | `complete_forecast` | Noktaları ve iş durumunu birlikte kaydeder |
| Grafik | [MonthExplorer.tsx L68](../frontend/src/routes/MonthExplorer.tsx#L68) | `MonthExplorer` | Ay, tahmin ve karşılaştırma sütunları |

## Kısa yanıtlar

- **En düşük WAPE neden seçilmedi?** Ham sıralama, terfi için gerekli kararlılık ve referans koşullarını hesaba katmaz. Önce rank_candidates, sonra run içindeki selected satırını gösterin.
- **Geleceği görüyor mu?** _evaluate her kesitte yalnızca y[:cut] ile eğitir. Sonraki 12 ay puanlama içindir. Son model tüm geçmişle tekrar eğitilir.
- **Neden geçen yılın aynısı?** seasonal_naive özellikle geçen yılın aynı ayını taşır. Hangi yöntemin seçildiğini rapordaki selected ve reason ile doğrulayın.
- **Simülasyon kaydoldu mu?** Önizleme CSV üretir. Kaydet düğmesi ayrı bir içe aktarma isteği yollar.
- **Her algoritma makine öğrenmesi mi?** Son değer bir referanstır. Holt düzey ve eğilim günceller. Extra Trees örneklerden bölme kuralları öğrenir.
