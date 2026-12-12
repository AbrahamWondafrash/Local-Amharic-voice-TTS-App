$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$env:HF_HOME = Join-Path $PSScriptRoot "models_cache\huggingface"

$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    Write-Error "Virtual environment .venv not found at $py. Please run setup_other_pc.bat first."
}

$bundledPyDir = Join-Path $PSScriptRoot "python"
$bundledPyExe = Join-Path $bundledPyDir "python.exe"
$cfgPath = Join-Path $PSScriptRoot ".venv\pyvenv.cfg"
if ((Test-Path $bundledPyExe) -and (Test-Path $cfgPath)) {
    $homeLine = Get-Content -LiteralPath $cfgPath -ErrorAction SilentlyContinue | Where-Object { $_ -match '^\s*home\s*=' } | Select-Object -First 1
    $currentHome = if ($homeLine) { ($homeLine -replace '^\s*home\s*=\s*', '').Trim() } else { "" }
    if ($currentHome -ne $bundledPyDir) {
        Write-Host "Updating portable virtual environment paths for this PC..."
        & $bundledPyExe -m venv --upgrade .venv
    }
}

Write-Host "Starting Amharic Voice Studio on http://127.0.0.1:8765 ..."
Start-Job -ScriptBlock {
    Start-Sleep -Seconds 2
    Start-Process "http://127.0.0.1:8765"
} | Out-Null

& $py -m uvicorn app.main:app --host 127.0.0.1 --port 8765
