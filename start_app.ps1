$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$env:HF_HOME = Join-Path $PSScriptRoot "models_cache\huggingface"

$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    Write-Error "Virtual environment .venv not found at $py"
}

Write-Host "Starting Amharic Voice Studio on http://127.0.0.1:8765 ..."
Start-Job -ScriptBlock {
    Start-Sleep -Seconds 2
    Start-Process "http://127.0.0.1:8765"
} | Out-Null

& $py -m uvicorn app.main:app --host 127.0.0.1 --port 8765
