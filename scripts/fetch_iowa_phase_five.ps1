param(
    [Parameter(Mandatory)] [ValidateSet('2024','2025')] [string] $Year,
    [Parameter(Mandatory)] [string] $Directory,
    [Parameter(Mandatory)] [string] $Python,
    [ValidateSet('Direct','Fresh','Resume')] [string] $Mode = 'Direct'
)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $Directory).Path
$gate = Join-Path $PSScriptRoot 'iowa_phase_five_holdout.py'
& $Python $gate verify-lock $root $Year
if ($LASTEXITCODE -ne 0) { throw 'An intact, unopened forecast lock is required.' }
$contract = Get-Content -LiteralPath (Join-Path $PSScriptRoot '../docs/contracts/iowa-phase-five-v1.json') -Raw | ConvertFrom-Json -AsHashtable
$dataset = $contract.holdouts[$Year].dataset_id
$target = (New-Item -ItemType Directory -Path (Join-Path $root "holdouts/$Year") -Force).FullName
$final = Join-Path $target "iowa-$Year.zip"
if (Test-Path -LiteralPath $final) { throw "The $Year archive is already present." }
$stamp = [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssfff')
$headers = Join-Path $target "$stamp-$Mode.headers.txt"
$part = Join-Path $target "iowa-$Year.partial"
$url = "https://idh-be.iowa.gov/api/v1/datasets/$dataset/rows.csv"
$curl = @('--fail','--silent','--show-error','--location','--max-time','240','--connect-timeout','12',
          '--dump-header', $headers, '--output', $part, '--write-out', 'HTTP %{http_code} bytes %{size_download}\n')
if ($Mode -eq 'Resume') {
    if (!(Test-Path -LiteralPath $part)) { throw 'There is no partial transfer to resume.' }
    $curl += @('--continue-at', '-')
} elseif (Test-Path -LiteralPath $part) {
    throw 'A partial transfer exists. Resume it or archive it before starting a fresh transfer.'
}
if ($Mode -eq 'Fresh') { $url += "?download_attempt=$stamp" }
& curl.exe @curl $url
if ($LASTEXITCODE -ne 0) { throw "curl exit $LASTEXITCODE. Any received bytes remain quarantined." }
$zip = [IO.Compression.ZipFile]::OpenRead($part)
try {
    if (!$zip.Entries.Count) { throw 'No file members in the annual archive.' }
} finally {
    $zip.Dispose()
}
Move-Item -LiteralPath $part -Destination $final
& $Python $gate audit $root $Year
if ($LASTEXITCODE -ne 0) {
    Move-Item -LiteralPath $final -Destination (Join-Path $target "$stamp-audit-failed.zip")
    throw 'The transfer failed the annual integrity audit and was quarantined.'
}
