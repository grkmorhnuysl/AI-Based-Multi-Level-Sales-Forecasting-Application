$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
docker info --format '{{.OSType}}' | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Docker Desktop Linux motorunu baslatin." }
if (-not (Test-Path -LiteralPath .env)) {
    $password = [Guid]::NewGuid().ToString('N') + [Guid]::NewGuid().ToString('N')
    (Get-Content -LiteralPath .env.example -Raw).Replace('replace-with-a-local-password', $password) |
        Set-Content -LiteralPath .env -Encoding ascii
}
foreach ($path in @('data/raw','data/canonical')) {
    New-Item -ItemType Directory -Path $path -Force | Out-Null
}
docker compose --profile web up -d --build --wait --wait-timeout 150
if ($LASTEXITCODE -ne 0) { throw 'Kurulum tamamlanamadi. docker compose --profile web logs' }
$address = docker compose --profile web port frontend 80
if ($LASTEXITCODE -ne 0) { throw 'Frontend portu bulunamadi.' }
Invoke-RestMethod -TimeoutSec 10 -Uri "http://$address/api/v1/health/ready" | Out-Null
Write-Host "Uygulama hazir. http://$address"
Write-Host "Demo > AutoML ile karsilastir > Tahmini hazirla"
