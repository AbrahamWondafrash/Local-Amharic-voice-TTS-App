@echo off
setlocal
cd /d "%~dp0"
powershell -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup_other_pc.ps1" %*
exit /b %ERRORLEVEL%
