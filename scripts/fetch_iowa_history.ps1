param(
    [Parameter(Mandatory)]
    [string] $Directory,

    [Parameter(Mandatory)]
    [string] $Contract,

    [switch] $Test
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$specification = Get-Content -LiteralPath $Contract -Raw | ConvertFrom-Json -AsHashtable
$root = (New-Item -ItemType Directory -Path $Directory -Force).FullName
$testYear = [string]$specification.test_year

if ($Test) {
    $sealPath = Join-Path $root 'seal.json'
    if (!(Test-Path -LiteralPath $sealPath) -or (Test-Path -LiteralPath (Join-Path $root 'test-opening.json'))) {
        throw 'Test download requires an intact forecast seal and an unopened test.'
    }
    $seal = Get-Content -LiteralPath $sealPath -Raw | ConvertFrom-Json -AsHashtable
    $contractHash = (Get-FileHash -LiteralPath $Contract).Hash.ToLowerInvariant()
    if ($seal.input_and_scoring_code_sha256[(Split-Path -Leaf $Contract)] -ne $contractHash) {
        throw 'This contract does not match the forecast seal.'
    }
    foreach ($file in $seal.evidence_sha256.Keys) {
        $digest = (Get-FileHash -LiteralPath (Join-Path $root $file)).Hash.ToLowerInvariant()
        if ($digest -ne $seal.evidence_sha256[$file]) { throw "Changed frozen file $file." }
    }
    $years = @($testYear)
} else {
    $years = $specification.annual_exports.Keys | Where-Object { $_ -ne $testYear } | Sort-Object
}

foreach ($year in $years) {
    $destination = Join-Path $root "iowa-$year.zip"
    if (Test-Path -LiteralPath $destination) { continue }
    $temporary = Join-Path $root "iowa-$year-download.part"
    $id = $specification.annual_exports[$year]
    $url = "https://idh-be.iowa.gov/api/v1/datasets/$id/rows.csv"
    Invoke-WebRequest -Uri $url -TimeoutSec 300 -OutFile $temporary
    $archive = [System.IO.Compression.ZipFile]::OpenRead($temporary)
    try {
        if (-not ($archive.Entries | Where-Object Name -Like '*.csv')) {
            throw "The Iowa export $id contains no CSV."
        }
    } finally {
        $archive.Dispose()
    }
    Move-Item -LiteralPath $temporary -Destination $destination
    Get-Item -LiteralPath $destination | Select-Object Name, Length
}
