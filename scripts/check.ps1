$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'check-backend.ps1')

& node --test (Join-Path $PSScriptRoot 'contracts.test.mjs')
if ($LASTEXITCODE -ne 0) { throw 'Contract tests failed.' }

Push-Location (Join-Path $PSScriptRoot '../frontend')
try {
    & npm ci
    if ($LASTEXITCODE -ne 0) { throw 'Frontend dependency install failed.' }
    & npm run build
    if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed.' }
} finally {
    Pop-Location
}
