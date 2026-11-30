# Iowa doğrudan aşırı uyum denetimi

[Rapor](RAPOR.md) · [Eğriler](egri-ozeti.png) · [Toplu sonuçlar](summary.json) · [Deney protokolü](protocol.json)

Paket, 2020–2023 geliştirme verisiyle yürütülen Aşama 5 model denetimini içerir. Raporu ve toplu sonuçları yerel veri olmadan inceleyebilirsin. Deneyin yeniden çalıştırılması için ekipteki doğrulanmış aylık geliştirme panelleri ve aşağıdaki kaynak kayıtları gerekir. Uygulama, 2024 ve 2025 test arşivleri ve eğitilmiş modeller bu komutlar için gerekli değildir.

## Gerekli yerel girdiler

Depo köküne göre yollar.

- `artifacts/evaluations/iowa-earlier-history/development-monthly.csv`
- `artifacts/evaluations/iowa-long-history/development-monthly.csv`
- `artifacts/evaluations/phase-five/training-2018-monthly.csv` ve `training-2018-bridge.json` aynı dizinde
- `artifacts/evaluations/phase-five/development-summary.json`
- `artifacts/evaluations/phase-five/sources/alfred/` altında `CPIAUCNS-2019-12-31.csv`, `CPIAUCNS-2020-12-31.csv`, `CPIAUCNS-2021-12-31.csv` ve `CPIAUCNS-2022-12-31.csv`

Ekipteki doğrulanmış geliştirme kopyasını yerleştir. Betik aylık panelleri önceki geliştirme kaydıyla, CPI dosyalarını da veri manifestindeki SHA-256 değerleriyle eşleştirir. [Araştırma ortamı ve kaynak envanteri](../../reproducibility/research-replay.md#araştırma-python-ortamı)

## Tekrar çalıştırma

Komutları depo kökünden çalıştır. Her koşu yeni bir yerel çıktı dizini açar. Betikler yayımlanan dosyaların üzerine yazmaz.

### PowerShell

```powershell
$source = 'docs/evidence/iowa-direct-overfit'
$run = 'artifacts/evaluations/iowa-direct-overfit-replay-' + [guid]::NewGuid().ToString('N')
New-Item -ItemType Directory -Path $run -ErrorAction Stop | Out-Null
foreach ($file in @('audit.py', 'protocol.json', 'views.py')) {
    Copy-Item -LiteralPath (Join-Path $source $file) -Destination $run -ErrorAction Stop
}
foreach ($script in @('audit.py', 'views.py')) {
    uv run --project backend --locked --with-requirements docs/reproducibility/requirements-research.lock.txt python (Join-Path $run $script)
    if ($LASTEXITCODE -ne 0) { throw "Denetim adımı başarısız: $script" }
}
```

### Bash

```bash
source_dir=docs/evidence/iowa-direct-overfit
mkdir -p artifacts/evaluations &&
run=$(mktemp -d artifacts/evaluations/iowa-direct-overfit-replay-XXXXXXXX) &&
cp "$source_dir/audit.py" "$source_dir/protocol.json" "$source_dir/views.py" "$run/" &&
uv run --project backend --locked --with-requirements docs/reproducibility/requirements-research.lock.txt python "$run/audit.py" &&
uv run --project backend --locked --with-requirements docs/reproducibility/requirements-research.lock.txt python "$run/views.py"
```

Kendi koşunun metriklerini [yayımlanan özetle](summary.json) karşılaştır. Süre ve tekrar dizininin yolu yeni koşuya aittir. Özgün Windows çalışmasının araştırma kilidi CRLF satır sonluydu. Temiz Git checkout’ında aynı paket sürümleri LF satır sonlarıyla geldiğinden bu metin dosyasının SHA-256 değeri farklıdır. Veri girdilerinin SHA-256 denetimi aynen uygulanır. [Özgün çalışmanın sonuçları](results.json) · [Korunan dosyaların kontrol kaydı](protected-state.json)
