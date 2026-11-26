$ErrorActionPreference = 'Stop'
$settings = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'letter_profit_settings.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$runtime = 'C:\Users\Q\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
if (-not (Test-Path -LiteralPath $runtime)) { $runtime = (Get-Command python -ErrorAction Stop).Source }
$outputParent = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\outputs\利润诊断刷新'))
$outputPath = Join-Path $outputParent (Get-Date -Format 'yyyyMMdd-HHmmss-fff')
$env:PYTHONIOENCODING = 'utf-8'
$analysisArgs = @((Join-Path $PSScriptRoot 'diagnose_letter_profit.py'), '--baseline', $settings.baseline, '--current', $settings.current, '--output', $outputPath)
if ($settings.latest) { $analysisArgs += @('--latest', $settings.latest) }
& $runtime @analysisArgs
if ($LASTEXITCODE -ne 0) { throw '诊断未完成，请根据上方提示检查数据或期间。' }
Write-Host ('结果已保存：' + $outputPath)
