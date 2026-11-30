# Araştırmayı tekrar çalıştırma

Komutları temiz bir checkout’ta çalıştır. Çıktı dizinleri `artifacts/evaluations/` altında Git dışında kalır. Çıktı dosyası zaten varsa yeni bir checkout veya yeni çıktı adı seç. Yerel özgün kanıt dizinleri, mühürler ve açılış makbuzları korunur. Yayımlanmış sonuçları tekrar çalıştırmak tarihsel tekrardır. Artık görülmüş dönemleri `docs/contracts/seen-periods-v2.json` üzerinden kontrol et.

## Araştırma Python ortamı

Uygulama kilidi ve araştırma kilidi ayrıdır. Örnek komutlardaki `uv run`, araştırma paketlerini geçici bir katmana kurar. Deney Python sürümü 3.12.14’tür. Tam liste [araştırma kilidinde](requirements-research.lock.txt). Linux x86-64 wheels kullanılırken XGBoost’un dağıtım bağımlılıkları da kurulabilir. Yalnız CPU ile çalıştır. İlk kurulumdan sonra aynı kilidi kullan.

```text
uv sync --project backend --locked --extra data --extra forecasting
uv run --project backend --locked --extra data --extra forecasting --with-requirements docs/reproducibility/requirements-research.lock.txt python -c "import catboost, numpy, pandas, scipy, xgboost; print(numpy.__version__, pandas.__version__, catboost.__version__, scipy.__version__, xgboost.__version__)"
```

Komutların kısaltması olarak yalnız o terminalde `research` kullanabilirsin. Önce kendi kabuğuna uygun satırı çalıştır.

```powershell
function research { uv run --project backend --locked --extra data --extra forecasting --with-requirements docs/reproducibility/requirements-research.lock.txt python @args; if ($LASTEXITCODE) { throw 'Araştırma komutu tamamlanmadı.' } }
```

```bash
research() { uv run --project backend --locked --extra data --extra forecasting --with-requirements docs/reproducibility/requirements-research.lock.txt python "$@"; }
```

## Birinci–dördüncü aşamalar

[Ekip kılavuzuyla](../../TEAM_GUIDE.md) Online Retail II workbook, canonical CSV ve profilini üret. Rolling bölümler için [ay başı araştırma kaydındaki](../evidence/ay-basi-kayan-pencere.md) ilk stock/repeat adımlarını sırayla çalıştır. Sonraki çalışmalardaki seçim ve kontrol referans CSV’leri bu adımlardan gelir. Eşleşen zaman ve kohortları kullan.

- **Aşama 1**. [Dört kapsam raporundaki](../evidence/four-scope-research-report.md) komutlar sistem denetimini, aktivite, pooled ve haftalık modelleri, Dominick’s ve Open Ecommerce tekrarlarını kapsar. Sözleşmeler her kapsama dondurulmuş dataset, tarih ve uygunluk kurallarını verir.
- **Aşama 2**. [Stratejik sonuçlardaki](../evidence/phase2-strategic-results.md) komutlar workbook–canonical tarih kesişimini, sipariş bağımlılığını, exposure ve kaynaktan aktarımı tekrarlar. BPS üç arşiv doğrulandıktan sonra aynı bölümdeki geliştirme ve doğrulama betiklerini çalıştır. Kapalı yıl rezervi korunur.
- **Aşama 3**. [Akademik sonuçlar](../evidence/phase3-academic-results.md) segment dağıtım komutunu ve ChileCompra şema örnekleme komutunu içerir. ChileCompra komutu ağdan dört 512 KiB önek ister.
- **Aşama 4**. [Ciro bileşimi](../evidence/phase4-mixture-revenue.md) komutu birinci–üçüncü aşamadan gelen ayrımlarla devam eder. [Iowa uzun geçmiş deneyi](../evidence/iowa-long-history.md) 2013–2018 ve 2019–2024 tarihsel karşılaştırmalarını belgeler.

Örnek bir Offline Online Retail II eğitimi veya kalibrasyonu `research -m app.baseline_experiment validation data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json artifacts/evaluations/baseline-validation-team.json` çağrısıyla tekrar edilebilir. Üretim model kuyruğunu [uygulama adımlarından](../../TEAM_GUIDE.md#uygulama-modelini-yeniden-çalıştırma) ayrı çalıştır.

## Iowa aşama beş, 2024’e kadar tarihsel eğitim tekrarı

Bu bölüm iki tarihsel geliştirme ve 2024 phase-five skorunu yeni checkout’ta ayrı çıktılara üretir. Ham arşivler ve tarihli kaynaklar [envanterden](datasets.json) gelir. Orijinal 2018 ve 2024 sonuçları bugünkü tekrarın dışında tarihsel kanıt olarak korunur.

```text
research scripts/research_data.py download iowa-2013 iowa-2014 iowa-2015 iowa-2016 iowa-2017 iowa-2019 iowa-2020 iowa-2021 iowa-2022 iowa-2023
research scripts/iowa_history_source.py artifacts/evaluations/iowa-earlier-history --first-year 2013
research scripts/iowa_history_source.py artifacts/evaluations/iowa-long-history --first-year 2019
research scripts/iowa_history_experiment.py develop artifacts/evaluations/iowa-earlier-history --contract docs/contracts/iowa-long-history-fallback-v1.json
research scripts/iowa_history_experiment.py develop artifacts/evaluations/iowa-long-history --contract docs/contracts/iowa-long-history-v1.json
```

ALFRED dosyalarını almak için envanterdeki `alfred-*` kimliklerini listele ve indir. Bash'te `mapfile -t vintages < <(research scripts/research_data.py list | awk '$1 ~ /^alfred-/ {print $1}')` ardından `research scripts/research_data.py download "${vintages[@]}"` çalıştır. PowerShell’de `$vintages = research scripts/research_data.py list | ForEach-Object { ($_ -split '\s+')[0] } | Where-Object { $_ -like 'alfred-*' }` ve `research scripts/research_data.py download @vintages` çalıştır. Bu adım Iowa `phase-five` dizinini oluşturur. İki katalog HTML’sini elle envanter konumuna alıp doğrula.

```text
research scripts/research_data.py download iowa-2018
research scripts/iowa_history_experiment.py test artifacts/evaluations/iowa-earlier-history --contract docs/contracts/iowa-long-history-fallback-v1.json
research scripts/iowa_phase_five.py develop artifacts/evaluations/phase-five
research scripts/research_data.py verify iowa-2024-catalog iowa-2025-catalog
research scripts/iowa_phase_five.py seal artifacts/evaluations/phase-five --year 2024
research scripts/iowa_phase_five_diagnostics.py artifacts/evaluations/phase-five
```

2024 ZIP’ini [manuel kurulumdan](data-sources.md#manuel-kaynaklar) sonra önce `iowa-2024` kimliğiyle doğrula. Legacy testte `artifacts/evaluations/iowa-long-history/iowa-2024.zip` kullanılır. Aynı dosyanın bir kopyasını yeni `artifacts/evaluations/phase-five/holdouts/2024/iowa-2024.zip` yoluna yerleştir. Ardından tarihsel tekrarları çalıştır.

```text
research scripts/iowa_history_experiment.py test artifacts/evaluations/iowa-long-history --contract docs/contracts/iowa-long-history-v1.json
research scripts/iowa_phase_five_holdout.py audit artifacts/evaluations/phase-five 2024
research scripts/iowa_phase_five_holdout.py open artifacts/evaluations/phase-five 2024
```

Aralık kalibrasyonu, 2024 archive gate ve açılıştan önce yapılmalı. Envanterde belirtilen kaynaklar olmadan saf eğitim veya ağ denemesi dışındaki adımlar bekler. Yürütülen komutlar kendi makinenin tarihli mühürlerini üretir. Ortak seed ve sürümlerle dahi farklı platformlarda ham dosya ve değerlendirme hash’leri ayrı konulardır.

## Iowa doğrudan aşırı uyum denetimi

2020–2023 geliştirme dönemleriyle sınırlı eğitim kaybı, karmaşıklık ve normalizasyon denetiminin raporu ile Windows ve Bash tekrar adımları ayrı pakette yer alır. Bu koşu için 2024 ve 2025 test girdileri gerekmez. [Denetim paketi](../evidence/iowa-direct-overfit/README.md)

## Özgün mühürle 2025 Ocak–Ağustos

2025 tablosunu kontrol etmek için [kimlik içermeyen metrik özeti](evidence/iowa-2025-jan-aug-metrics.json) kullanılabilir. Bağımsız skorun aslı Windows’ta özgün **2025 nokta tahmini ve kohort dosyasıyla** üretildi. Asıl mühürlerin SHA-256’sı `273aa7bc81a69723b6a638b6e4870d9582cf4a16165bc29997fb03aeb27134f8` (2025) ve `51c3e4a8d3d551cb17ec39eae13a652e68b5e0cadf28d8067819493c15a722d8` (2024).

Ekip içi salt okunur kanıt paketini ayrı bir Windows checkout’tan kullan. Paket 2024 ve 2025 mühürleri, forecast NPZ’leri, 2024 kalibrasyonu ve açılış kanıtı, 2018 ve 2024 legacy skorları, 2025 yapısal denetimi ve karantina ZIP’ini içerir. [Paket envanteri](frozen-iowa-2025.json) tüm zorunlu girişleri ve SHA-256 değerlerini verir. Açılmış özgün `holdouts/2025-jan-aug/` çıktısını ayrı kanıt olarak sakla. Taze checkout’ta bu çıktı yolu boş olmalı. Betik, kaynakların yanı sıra kodun satır sonları dahil checkout’taki mühürlü baytları doğrular.

```powershell
research scripts/stage_iowa_frozen.py ../iowa-private-bundle
$out = 'artifacts/evaluations/phase-five'
$manifest = Get-Content docs/reproducibility/datasets.json -Raw | ConvertFrom-Json
$raw = ($manifest.files | Where-Object id -eq 'iowa-2025-fresh').path
research scripts/research_data.py verify --deep iowa-2025-fresh
research scripts/iowa_phase_five_jan_aug.py prepare $out $raw
research scripts/iowa_phase_five_jan_aug.py audit $out $raw
research scripts/iowa_phase_five_jan_aug.py evaluate $out $raw
```

Bu yol özgün 2025 tahminlerini tekrar eğitmeden sekiz ayı puanlar. Eylül–Aralık arşivde karantinada kalır. 2025’in tam-yıl `open` komutunu çalıştırma. Özgün mühür ve aralık çıktıları Windows yol biçimi içerir. Linux’ta özgün tarihsel paketi yeniden açmak yerine metrik özetini doğrula veya ayrı checkout’ta araştırmayı 2024’e kadar tekrar et. Yeni bir 2025 tarihsel model tekrarının özgün skorla aynı kanıt düzeyini taşıdığı varsayılmaz.
