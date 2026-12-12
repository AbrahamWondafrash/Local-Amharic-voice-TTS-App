param(
    [ValidateSet("prompt", "auto", "cpu", "cuda")]
    [string]$Mode = "prompt",
    [switch]$Force,
    [switch]$SkipModelCheck,
    [switch]$NoPause,
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Wait-ExitPrompt {
    if ($NoPause -or -not [Environment]::UserInteractive) {
        return
    }
    Write-Host ""
    Read-Host "Press Enter to close this window" | Out-Null
}

function Find-Uv {
    $cmd = Get-Command uv -ErrorAction SilentlyContinue
    if ($cmd -and (Test-Path $cmd.Source)) {
        return $cmd.Source
    }
    $candidates = @(
        (Join-Path $env:USERPROFILE ".local\bin\uv.exe"),
        (Join-Path $env:LOCALAPPDATA "uv\uv.exe"),
        (Join-Path $env:CARGO_HOME "bin\uv.exe")
    ) | Where-Object { $_ -and (Test-Path $_) }
    if ($candidates.Count -gt 0) {
        return $candidates[0]
    }
    return $null
}

function Find-SystemPython311Plus {
    $candidates = @()
    $pyLauncher = Get-Command py -ErrorAction SilentlyContinue
    if ($pyLauncher) {
        foreach ($ver in @("-3.11", "-3.12", "-3.13", "-3")) {
            try {
                $exe = & $pyLauncher.Source $ver -c "import sys; print(sys.executable)" 2>$null
                if ($LASTEXITCODE -eq 0 -and $exe -and (Test-Path $exe)) {
                    $candidates += $exe.Trim()
                }
            } catch {
            }
        }
    }
    $pyCmds = Get-Command python -All -ErrorAction SilentlyContinue
    foreach ($p in $pyCmds) {
        if ($p.Source -and ($p.Source -notlike "*\WindowsApps\python.exe") -and (Test-Path $p.Source)) {
            $candidates += $p.Source
        }
    }
    foreach ($exe in ($candidates | Select-Object -Unique)) {
        try {
            $ok = & $exe -c "import sys; print(int(sys.version_info >= (3, 11)))" 2>$null
            if ($LASTEXITCODE -eq 0 -and $ok.Trim() -eq "1") {
                return $exe
            }
        } catch {
        }
    }
    return $null
}

function Get-VenvHealth {
    $venvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
    $pyvenvCfg = Join-Path $PSScriptRoot ".venv\pyvenv.cfg"
    if (-not (Test-Path $venvPython)) {
        return @{ Exists = $false; Valid = $false; Reason = "not present" }
    }
    if (Test-Path $pyvenvCfg) {
        $homeLine = Get-Content $pyvenvCfg -ErrorAction SilentlyContinue | Where-Object { $_ -match '^\s*home\s*=' } | Select-Object -First 1
        if ($homeLine) {
            $homeDir = ($homeLine -replace '^\s*home\s*=\s*', '').Trim()
            if (-not $homeDir -or -not (Test-Path $homeDir)) {
                return @{ Exists = $true; Valid = $false; Reason = "points to missing base Python at '$homeDir' (copied from another PC)" }
            }
        }
    }
    try {
        $null = & $venvPython -c "import sys; print(sys.version)" 2>$null
        if ($LASTEXITCODE -ne 0) {
            return @{ Exists = $true; Valid = $false; Reason = "python executable failed to launch" }
        }
    } catch {
        return @{ Exists = $true; Valid = $false; Reason = "python executable failed to launch" }
    }
    return @{ Exists = $true; Valid = $true; Reason = "ok"; Python = $venvPython }
}

function Get-HardwareSummary {
    $ramGB = $null
    try {
        $cs = Get-CimInstance Win32_ComputerSystem -ErrorAction SilentlyContinue
        if ($cs -and $cs.TotalPhysicalMemory) {
            $ramGB = [math]::Round($cs.TotalPhysicalMemory / 1GB, 1)
        }
    } catch {
    }

    $gpuName = $null
    $vramGB = $null
    $nvidiaSmi = Get-Command nvidia-smi -ErrorAction SilentlyContinue
    if ($nvidiaSmi) {
        try {
            $lines = @(& $nvidiaSmi.Source --query-gpu=name,memory.total --format=csv,noheader,nounits 2>$null)
            $firstLine = $lines | Where-Object {
                $_ -and $_.Trim() -and ($_ -notmatch "NVIDIA-SMI has failed|No devices were found")
            } | Select-Object -First 1
            if ($firstLine) {
                $parts = $firstLine.Split(",")
                $gpuName = $parts[0].Trim()
                if ($parts.Length -ge 2) {
                    $mb = 0.0
                    if ([double]::TryParse($parts[1].Trim(), [ref]$mb)) {
                        $vramGB = [math]::Round($mb / 1024.0, 1)
                    }
                }
            }
        } catch {
        }
    }

    if (-not $gpuName) {
        try {
            $nvCtrl = Get-CimInstance Win32_VideoController -ErrorAction SilentlyContinue |
                Where-Object { $_.Name -match "NVIDIA" } |
                Select-Object -First 1
            if ($nvCtrl) {
                $gpuName = $nvCtrl.Name.Trim()
            }
        } catch {
        }
    }

    return @{
        RamGB = $ramGB
        HasNvidiaGpu = [bool]$gpuName
        GpuName = $gpuName
        VramGB = $vramGB
    }
}

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  Amharic Voice Studio - Other PC / Portable Setup" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

$hw = Get-HardwareSummary
$ramText = if ($hw.RamGB) { "$($hw.RamGB) GB" } else { "Unknown" }
Write-Host "System RAM      : $ramText"
if ($hw.HasNvidiaGpu) {
    $vramText = if ($hw.VramGB) { "$($hw.VramGB) GB VRAM" } else { "VRAM unknown" }
    Write-Host "NVIDIA GPU      : $($hw.GpuName) ($vramText)" -ForegroundColor Green
} else {
    Write-Host "NVIDIA GPU      : None detected (will run in CPU mode)" -ForegroundColor Yellow
}

if ($hw.RamGB -and $hw.RamGB -lt 12 -and -not $hw.HasNvidiaGpu) {
    Write-Host ""
    Write-Host "Hardware Note   : On CPU-only PCs with <12 GB RAM, Meta MMS Amharic" -ForegroundColor Yellow
    Write-Host "                  and Edge TTS run fastest; OmniVoice cloning runs slower" -ForegroundColor Yellow
    Write-Host "                  and uses ~4-6 GB RAM (close heavy apps if tight)." -ForegroundColor Yellow
}
elseif ($hw.VramGB -and $hw.VramGB -lt 5) {
    Write-Host ""
    Write-Host "Hardware Note   : Your GPU has $($hw.VramGB) GB VRAM. If OmniVoice hits" -ForegroundColor Yellow
    Write-Host "                  GPU memory limits, switch to Meta MMS / Edge TTS or CPU mode." -ForegroundColor Yellow
}

# Choose CPU vs CUDA
$targetBackend = if ($hw.HasNvidiaGpu) { "cu128" } else { "cpu" }
if ($Mode -eq "cpu") {
    $targetBackend = "cpu"
} elseif ($Mode -eq "cuda") {
    $targetBackend = "cu128"
} elseif ($Mode -eq "prompt") {
    Write-Host ""
    Write-Host "Choose PyTorch build to install into .venv:"
    Write-Host "  [1] CPU-only    (Smaller download ~1.5-2 GB, works on ANY Windows PC)"
    Write-Host "  [2] NVIDIA CUDA (Much faster OmniVoice cloning/design; ~6-8 GB, NVIDIA GPU required)"
    $defaultChoice = if ($hw.HasNvidiaGpu) { "2" } else { "1" }
    $choice = Read-Host "Enter choice [1/2] (default: $defaultChoice)"
    if ([string]::IsNullOrWhiteSpace($choice)) {
        $choice = $defaultChoice
    }
    if ($choice.Trim() -eq "2") {
        $targetBackend = "cu128"
    } else {
        $targetBackend = "cpu"
    }
}

Write-Host ""
Write-Host "Selected Backend: $targetBackend" -ForegroundColor Cyan

# Check existing .venv
$venvHealth = Get-VenvHealth
$shouldBuildVenv = $true
if ($venvHealth.Exists -and -not $venvHealth.Valid) {
    Write-Host "[!] Existing .venv is unusable: $($venvHealth.Reason)" -ForegroundColor Yellow
    Write-Host "    It will be removed and rebuilt cleanly for this PC." -ForegroundColor Yellow
} elseif ($venvHealth.Exists -and $venvHealth.Valid) {
    if ($Force) {
        Write-Host "[!] -Force specified: rebuilding existing .venv." -ForegroundColor Yellow
    } elseif ($Mode -eq "prompt") {
        Write-Host "[OK] Working .venv already exists on this PC." -ForegroundColor Green
        $ans = Read-Host "Rebuild/reinstall .venv with '$targetBackend'? [y/N]"
        if ($ans.Trim().ToLowerInvariant() -notin @("y", "yes")) {
            $shouldBuildVenv = $false
        }
    } else {
        Write-Host "[OK] Working .venv already exists on this PC (pass -Force to rebuild)." -ForegroundColor Green
        $shouldBuildVenv = $false
    }
}

$uvExe = Find-Uv
$sysPython = if (-not $uvExe) { Find-SystemPython311Plus } else { $null }

if ($DryRun) {
    Write-Host ""
    Write-Host "[DRY RUN] No files or environments will be modified." -ForegroundColor Magenta
    Write-Host "[DRY RUN] Would rebuild .venv : $shouldBuildVenv"
    Write-Host "[DRY RUN] uv executable       : $(if ($uvExe) { $uvExe } else { 'not installed (would auto-install uv or use system Python)' })"
    if ($sysPython) {
        Write-Host "[DRY RUN] System Python 3.11+ : $sysPython"
    }
    $omniModel = Join-Path $PSScriptRoot "models_cache\repos\Lab-et--omnivoice-amharic\model.safetensors"
    $mmsModel = Join-Path $PSScriptRoot "models_cache\repos\facebook--mms-tts-amh\model.safetensors"
    Write-Host "[DRY RUN] OmniVoice cached    : $(Test-Path $omniModel)"
    Write-Host "[DRY RUN] MMS-TTS cached      : $(Test-Path $mmsModel)"
    Wait-ExitPrompt
    exit 0
}

if ($shouldBuildVenv) {
    if ($venvHealth.Exists) {
        Write-Host "Removing old .venv folder..." -ForegroundColor Yellow
        Remove-Item -Path (Join-Path $PSScriptRoot ".venv") -Recurse -Force
    }

    if (-not $uvExe) {
        Write-Host "Installing uv package manager (handles Python 3.11 + fast package setup)..." -ForegroundColor Cyan
        try {
            $installScript = Invoke-RestMethod -Uri "https://astral.sh/uv/install.ps1" -TimeoutSec 30
            Invoke-Expression $installScript
            $uvExe = Find-Uv
        } catch {
            Write-Host "[!] Could not download uv automatically ($($_.Exception.Message)). Checking system Python..." -ForegroundColor Yellow
        }
    }

    if ($uvExe) {
        Write-Host "Using uv: $uvExe" -ForegroundColor Green
        $env:UV_HTTP_TIMEOUT = "180"
        Write-Host "Creating .venv with Python 3.11..." -ForegroundColor Cyan
        & $uvExe venv --python 3.11 .venv
        if ($LASTEXITCODE -ne 0) {
            throw "uv venv creation failed with exit code $LASTEXITCODE"
        }

        $venvPy = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
        Write-Host "Installing dependencies ($targetBackend)... This may take a few minutes." -ForegroundColor Cyan
        & $uvExe pip install --python $venvPy --torch-backend $targetBackend -r (Join-Path $PSScriptRoot "pyproject.toml")
        if ($LASTEXITCODE -ne 0) {
            throw "Package installation failed with exit code $LASTEXITCODE"
        }
        & $uvExe pip install --python $venvPy "pytest>=8.0.0"
        if ($LASTEXITCODE -ne 0) {
            Write-Host "[!] Optional pytest install skipped (exit code $LASTEXITCODE)." -ForegroundColor Yellow
        }
    } else {
        if (-not $sysPython) {
            $sysPython = Find-SystemPython311Plus
        }
        if (-not $sysPython) {
            throw "Neither uv nor Python 3.11+ could be found. Please install Python 3.11+ from https://www.python.org/downloads/ (check 'Add Python to PATH') and re-run setup_other_pc.bat."
        }
        Write-Host "Using system Python: $sysPython" -ForegroundColor Green
        & $sysPython -m venv .venv
        if ($LASTEXITCODE -ne 0) {
            throw "python -m venv failed with exit code $LASTEXITCODE"
        }
        $venvPy = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
        & $venvPy -m pip install --upgrade pip

        $torchIndex = if ($targetBackend -eq "cpu") {
            "https://download.pytorch.org/whl/cpu"
        } else {
            "https://download.pytorch.org/whl/cu128"
        }
        Write-Host "Installing PyTorch ($targetBackend) from $torchIndex..." -ForegroundColor Cyan
        & $venvPy -m pip install --prefer-binary --index-url $torchIndex torch torchaudio
        if ($LASTEXITCODE -ne 0) {
            throw "PyTorch installation failed with exit code $LASTEXITCODE"
        }

        $depsScript = @'
import json, tomllib
with open("pyproject.toml", "rb") as f:
    deps = tomllib.load(f)["project"]["dependencies"]
print(json.dumps(deps))
'@
        $depsRaw = $depsScript | & $venvPy -
        if ($LASTEXITCODE -ne 0) {
            throw "Failed to parse dependencies from pyproject.toml"
        }
        $deps = $depsRaw | ConvertFrom-Json
        Write-Host "Installing application dependencies..." -ForegroundColor Cyan
        & $venvPy -m pip install --prefer-binary --extra-index-url $torchIndex @deps
        if ($LASTEXITCODE -ne 0) {
            throw "Application dependency installation failed with exit code $LASTEXITCODE"
        }
    }
}

$venvPy = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

# Check local model cache
if (-not $SkipModelCheck) {
    $omniModel = Join-Path $PSScriptRoot "models_cache\repos\Lab-et--omnivoice-amharic\model.safetensors"
    $mmsModel = Join-Path $PSScriptRoot "models_cache\repos\facebook--mms-tts-amh\model.safetensors"
    $hasOmni = Test-Path $omniModel
    $hasMms = Test-Path $mmsModel

    Write-Host ""
    if ($hasOmni -and $hasMms) {
        Write-Host "[OK] Offline models present in models_cache\repos (ready offline)." -ForegroundColor Green
    } else {
        Write-Host "[!] Some offline models are missing from models_cache\repos:" -ForegroundColor Yellow
        Write-Host "    - Lab-et/omnivoice-amharic : $(if ($hasOmni) { 'Present' } else { 'Missing (~3.1 GB)' })"
        Write-Host "    - facebook/mms-tts-amh     : $(if ($hasMms) { 'Present' } else { 'Missing (~139 MB)' })"
        if ($Mode -eq "prompt") {
            $dlChoice = Read-Host "Download missing offline models now? [Y/n] (Note: Edge TTS works without downloading)"
            if ([string]::IsNullOrWhiteSpace($dlChoice) -or $dlChoice.Trim().ToLowerInvariant() -in @("y", "yes")) {
                & $venvPy (Join-Path $PSScriptRoot "download_models.py")
                if ($LASTEXITCODE -ne 0) {
                    Write-Host "[!] Model download did not finish cleanly. You can resume later by running:" -ForegroundColor Yellow
                    Write-Host "    .venv\Scripts\python.exe download_models.py" -ForegroundColor Yellow
                }
            }
        } else {
            Write-Host "    Run '.venv\Scripts\python.exe download_models.py' whenever you want offline models." -ForegroundColor Yellow
        }
    }
}

# Smoke import verification
Write-Host ""
Write-Host "Verifying installed environment..." -ForegroundColor Cyan
$env:HF_HOME = Join-Path $PSScriptRoot "models_cache\huggingface"
$verifyScript = @'
import sys
import torch
import fastapi
import uvicorn
import edge_tts
import omnivoice
import transformers
import parselmouth
import soundfile
import imageio_ffmpeg
import app.main

cuda_ok = torch.cuda.is_available()
gpu = torch.cuda.get_device_name(0) if cuda_ok else "CPU"
print(f"Python      : {sys.version.split()[0]}")
print(f"PyTorch     : {torch.__version__} (Active device: {gpu})")
print(f"OmniVoice   : {getattr(omnivoice, '__version__', 'installed')}")
print(f"Transformers: {transformers.__version__}")
print(f"App Import  : OK")
'@
$verifyScript | & $venvPy -
if ($LASTEXITCODE -ne 0) {
    throw "Environment verification failed."
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Green
Write-Host "  Setup Complete!" -ForegroundColor Green
Write-Host "  Double-click start_app.bat to open Amharic Voice Studio" -ForegroundColor Green
Write-Host "  at http://127.0.0.1:8765" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Green
Wait-ExitPrompt
