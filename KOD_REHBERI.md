# Satış tahmini · Kod rehberi

**Jüri provası** için [hızlı erişimi](docs/SUNUM_HIZLI_ERISIM.md) açın. Ctrl+F ile özellik arayın. GitHub satır bağlantısını izleyin veya VS Code içinde Ctrl+P ile dosya adını, ardından Ctrl+Shift+O ile sembolü arayın.

[Kaynak haritası](docs/MIMARI.md) · [Veri akışı](docs/VERI_AKISI.md) · [Modeller](docs/MODELLER.md) · [Tüm HTTP uçları](docs/API_REHBERI.md) · [Tablolar](docs/VERITABANI.md)

| Özellik | Kaynak | Sembol | Görev |
|---|---|---|---|
| Giriş | [Account.tsx L7](frontend/src/routes/Account.tsx#L7) | `Gate` | Kayıt veya giriş isteğini gönderir |
| Kimlik | [accounts.py L64](backend/app/accounts.py#L64) | `enter` | Hesap oluşturur veya parolayı denetler |
| Oturum | [accounts.py L34](backend/app/accounts.py#L34) | `current` | Çerezden geçerli hesabı bulur |
| Erişim | [main.py L52](backend/app/main.py#L52) | `require_session` | Korunan uçlara giriş şartı koyar |
| Çıkış | [accounts.py L56](backend/app/accounts.py#L56) | `logout` | Oturumu ve çerezi siler |
| Sayfalar | [AppRoutes.tsx L16](frontend/src/routes/AppRoutes.tsx#L16) | `Layout` | Seçili veri kimliğini taşır |
| HTTP | [api.ts L20](frontend/src/api.ts#L20) | `request` | JSON ve bağlantı hatalarını ayırır |
| Hazır | [SalesData.tsx L27](frontend/src/routes/SalesData.tsx#L27) | `ReadyDatasets` | Örnek seçimini başlatır |
| Tekilleştirme | [ready_datasets.py L59](backend/app/ready_datasets.py#L59) | `find_or_import` | Aynı içeriğin kimliğini arar |
| Yükleme | [SalesData.tsx L82](frontend/src/routes/SalesData.tsx#L82) | `Upload` | CSV ve üst veri gönderir |
| Doğrulama | [canonical_csv.py L81](backend/app/canonical_csv.py#L81) | `validate_canonical_csv` | Satır ve alan kurallarını uygular |
| Kaydetme | [dataset_import.py L144](backend/app/dataset_import.py#L144) | `_insert_snapshot` | Veri kümesiyle satışları yazar |
| İçe-aktarma | [dataset_import.py L224](backend/app/dataset_import.py#L224) | `import_csv` | İstek anahtarını ve doğrulamayı yönetir |
| Laboratuvar | [Lab.tsx L52](frontend/src/routes/Lab.tsx#L52) | `Lab` | Parametreler, grafik ve senaryo sabitleme |
| Üretici | [synthetic.py L32](backend/app/synthetic.py#L32) | `generate` | Tohum, büyüme ve kampanyadan satış üretir |
| Simülasyon | [synthetic.py L93](backend/app/synthetic.py#L93) | `compare` | Son yılı ayırıp on yöntemi karşılaştırır |
| Geçmiş | [SalesData.tsx L162](frontend/src/routes/SalesData.tsx#L162) | `HistorySeries` | Ayları ve eksik dönemleri gösterir |
| Toplama | [monthly_sales.py L72](backend/app/monthly_sales.py#L72) | `_aggregate` | Kapsam ve hedefe göre SQL toplamı alır |
| Kapsam | [SeriesFields.tsx L51](frontend/src/routes/SeriesFields.tsx#L51) | `seriesPayload` | Şirket, ülke, müşteri veya ürün seçimini taşır |
| Kalite | [automl_monitor.py L14](backend/app/automl_monitor.py#L14) | `quality` | Veri kalitesi sonucunu hazırlar |
| Eğitim | [Training.tsx L63](frontend/src/routes/Training.tsx#L63) | `Training` | Form ve iş takibini yönetir |
| Parametre | [AutoML.tsx L46](frontend/src/routes/AutoML.tsx#L46) | `trainingOptions` | Seçimi eğitim isteğine dönüştürür |
| Yönlendirme | [training.py L10](backend/app/training.py#L10) | `submit_training` | Klasik deney ve AutoML ayrımı |
| Referans | [baseline_experiment.py L64](backend/app/baseline_experiment.py#L64) | `choose_baseline` | Klasik doğrulama kararı |
| Sözleşme | [schemas.py L20](backend/app/schemas.py#L20) | `TrainingRequest` | İzin verilen alan ve tipler |
| Kuyruk | [run_queue.py L44](backend/app/run_queue.py#L44) | `claim_next` | Sıradaki işi kilitler |
| İşçi | [worker.py L37](backend/app/worker.py#L37) | `process_once` | Eğitim veya tahmin işini çalıştırır |
| Profil | [automl.py L133](backend/app/automl.py#L133) | `inspect_series` | Uygun adayları belirler |
| Bölme | [automl.py L125](backend/app/automl.py#L125) | `_cuts` | Yıllık doğrulama başlangıçlarını seçer |
| Backtesting | [automl.py L248](backend/app/automl.py#L248) | `_evaluate` | Her başlangıçta yeniden eğitir ve ölçer |
| WAPE | [forecast_metrics.py L26](backend/app/forecast_metrics.py#L26) | `percentage_errors` | Toplam mutlak hata oranı ve sapma |
| MAE | [baselines.py L79](backend/app/baselines.py#L79) | `metrics` | Ay bazında mutlak ve karesel hatalar |
| Eleme | [automl.py L307](backend/app/automl.py#L307) | `_gate` | Terfi koşullarını denetler |
| Sıralama | [automl.py L343](backend/app/automl.py#L343) | `rank_candidates` | Ham birinciyi ve öneriyi ayırır |
| Seçim | [automl.py L369](backend/app/automl.py#L369) | `run` | Manuel tercih, öneri ve referans sırası |
| Adet×fiyat | [automl.py L228](backend/app/automl.py#L228) | `_fit` | Ürün adetleriyle geçmiş medyan fiyatı birleştirir |
| Yöntemler | [automl_estimators.py L86](backend/app/automl_estimators.py#L86) | `estimate` | Naive, mevsimsel, ortalamalar, drift ve takvim |
| Theta/Holt | [automl_estimators.py L75](backend/app/automl_estimators.py#L75) | `forecast_smoothed` | Düzeyi ve eğilimi tahmine dönüştürür |
| SES | [automl_estimators.py L19](backend/app/automl_estimators.py#L19) | `_smooth` | Düzey ve eğilimi günceller |
| SBA/TSB | [automl_estimators.py L30](backend/app/automl_estimators.py#L30) | `_intermittent` | Kesikli talebin miktarını ve sıklığını ayırır |
| Ensemble | [automl_estimators.py L50](backend/app/automl_estimators.py#L50) | `_nested` | İç yıllardaki hatadan ağırlık üretir |
| Ağaçlar | [extra_trees.py L16](backend/app/forecasting/extra_trees.py#L16) | `forecast_extra_trees` | Extra Trees özellikleri ve özyinelemeli tahmin |
| Sürüm | [automl_store.py L297](backend/app/automl_store.py#L297) | `train_automl` | Kontrol noktalarını ve sürümü kaydeder |
| Etkinleştirme | [automl_store.py L266](backend/app/automl_store.py#L266) | `activate` | Önceki modele dönüşü yönetir |
| Değerlendirme | [AutoML.tsx L211](frontend/src/routes/AutoML.tsx#L211) | `Comparison` | Başarı ve seçim nedenlerini gösterir |
| Açıklama | [ModelMethodGuide.tsx L224](frontend/src/routes/ModelMethodGuide.tsx#L224) | `evaluateModelGuide` | Yönteme özel uygunluk değerlendirmesi |
| Sinyaller | [modelGuideSignals.ts L80](frontend/src/routes/modelGuideSignals.ts#L80) | `modelGuideSignals` | Geçmişten uygunluk göstergeleri çıkarır |
| Tahmin | [Forecast.tsx L62](frontend/src/routes/Forecast.tsx#L62) | `ForecastPage` | Model ve hedef dönem seçimi |
| Bütünlük | [forecast_jobs.py L214](backend/app/forecast_jobs.py#L214) | `load_artifact` | Dosya özeti ve sürüm doğrulaması |
| Hesaplama | [forecast_jobs.py L451](backend/app/forecast_jobs.py#L451) | `forecast` | Kayıtlı modeli tahmin için açar |
| Sonuç | [run_queue.py L126](backend/app/run_queue.py#L126) | `complete_forecast` | Noktaları ve iş durumunu birlikte kaydeder |
| Grafik | [MonthExplorer.tsx L68](frontend/src/routes/MonthExplorer.tsx#L68) | `MonthExplorer` | Ay, tahmin ve karşılaştırma sütunları |
| Arşiv | [Forecast.tsx L49](frontend/src/routes/Forecast.tsx#L49) | `SavedForecastsPage` | Kayıtlı tahminlere erişim |
| Liste | [forecast_jobs.py L502](backend/app/forecast_jobs.py#L502) | `list_forecasts` | Tamamlanan işleri filtreler |
| İzleme | [automl_monitor.py L28](backend/app/automl_monitor.py#L28) | `review` | Gerçekleşen aylarla tahmini karşılaştırır |
| Ay-içi | [day21_revenue.py L99](backend/app/day21_revenue.py#L99) | `predict` | Kalan günlerin ciro bütçesini düzeltir |
| Şema | [migrate.py L14](backend/app/migrate.py#L14) | `migrate` | Sıralı SQL dosyalarını uygular |
| Sunum | [Presentation.tsx L72](frontend/src/routes/Presentation.tsx#L72) | `Deck` | Slayt bileşenini oluşturur |
