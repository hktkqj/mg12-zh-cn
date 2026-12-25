@echo off
setlocal
where.exe pwsh.exe >nul 2>&1
if errorlevel 1 (
  echo PowerShell 7 is required. Please see README.md.
  pause
  exit /b 1
)
pwsh.exe -NoProfile -File "%~dp0Manage.ps1"
pause
