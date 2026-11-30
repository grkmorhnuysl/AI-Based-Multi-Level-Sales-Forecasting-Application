$ErrorActionPreference = 'Stop'
Push-Location (Join-Path $PSScriptRoot '../backend')
try {
    & uv sync --locked --extra data --extra forecasting
    if ($LASTEXITCODE -ne 0) { throw 'Backend dependency sync failed.' }
    & uv run --locked --no-sync ruff check .
    if ($LASTEXITCODE -ne 0) { throw 'Backend lint failed.' }
    & uv run --locked --no-sync ruff format --check .
    if ($LASTEXITCODE -ne 0) { throw 'Backend format check failed.' }
    & uv run --locked --extra data --extra forecasting --with-requirements ../docs/reproducibility/requirements-research.lock.txt python -m pytest
    if ($LASTEXITCODE -ne 0) { throw 'Backend tests failed.' }
} finally {
    Pop-Location
}
