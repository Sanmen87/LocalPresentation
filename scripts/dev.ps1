param([ValidateSet('backend', 'frontend')][string]$Service = 'backend')
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
if ($Service -eq 'backend') {
    & "$projectRoot\.venv\Scripts\python.exe" -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8765 --reload
} else {
    Set-Location -LiteralPath (Join-Path $projectRoot 'frontend')
    & npm.cmd run dev
}
