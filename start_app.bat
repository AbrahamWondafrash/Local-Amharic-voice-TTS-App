@echo off
setlocal
cd /d "%~dp0"
set HF_HOME=%~dp0models_cache\huggingface
if not exist ".venv\Scripts\python.exe" (
  echo Virtual environment .venv not found. Please run setup_other_pc.bat first.
  pause
  exit /b 1
)
if exist "python\python.exe" if exist ".venv\pyvenv.cfg" (
  findstr /I /C:"home = %~dp0python" ".venv\pyvenv.cfg" >nul
  if errorlevel 1 (
    echo Updating portable virtual environment paths for this PC...
    "python\python.exe" -m venv --upgrade .venv
  )
)
echo Starting Amharic Voice Studio on http://127.0.0.1:8765 ...
start "" cmd /c "timeout /t 2 /nobreak >nul && start http://127.0.0.1:8765"
".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8765
endlocal
