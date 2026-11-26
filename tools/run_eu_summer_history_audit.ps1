param(
    [string]$InputDir = "",
    [string]$RequestFile = ""
)

$repoRoot = Split-Path -Parent $PSScriptRoot
if (-not $InputDir) {
    $rawDateRoot = Join-Path $repoRoot "raw\data\2026.08.12"
    if (-not (Test-Path -LiteralPath $rawDateRoot -PathType Container)) {
        throw "Cannot locate the EU summer raw input directory."
    }
    $InputDir = $rawDateRoot
}
if (-not $RequestFile) {
    $queryRoot = Join-Path $repoRoot "wiki\queries"
    $requestCandidate = Get-ChildItem -LiteralPath $queryRoot -Filter "*.csv" |
        Where-Object { (Get-Content -LiteralPath $_.FullName -TotalCount 1 -Encoding UTF8) -eq "priority,direction,parent_asin,site,history_period,minimum_months,keepa_required_fields,sellersprite_required_fields,raw_file_status,gate_after_import" } |
        Select-Object -First 1
    if (-not $requestCandidate) {
        throw "Cannot locate the parent-ASIN request CSV."
    }
    $RequestFile = $requestCandidate.FullName
}

$jsonOutput = Get-ChildItem -LiteralPath (Join-Path $repoRoot "wiki\queries") -Filter "*.json" |
    Where-Object { Select-String -LiteralPath $_.FullName -Pattern '"ready_for_history_analysis"' -Quiet } |
    Select-Object -First 1
if (-not $jsonOutput) {
    throw "Cannot locate the baseline JSON output file."
}
$jsonOutput = $jsonOutput.FullName
$markdownOutput = [System.IO.Path]::ChangeExtension($jsonOutput, ".md")
$scriptPath = Join-Path $PSScriptRoot "validate_eu_summer_history.py"

python $scriptPath `
    --input-dir $InputDir `
    --request $RequestFile `
    --markdown-output $markdownOutput `
    --json-output $jsonOutput

$auditExit = $LASTEXITCODE
if ($auditExit -eq 0) {
    Write-Host "READY: raw exports passed the input audit."
} elseif ($auditExit -eq 2) {
    Write-Host "BLOCKED: review $markdownOutput"
} else {
    Write-Host "ERROR: auditor exited with code $auditExit"
}
exit $auditExit
