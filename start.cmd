@echo off
setlocal
set "TT_PWSH="
if exist "%ProgramFiles%\PowerShell\7\pwsh.exe" set "TT_PWSH=%ProgramFiles%\PowerShell\7\pwsh.exe"
if not defined TT_PWSH for %%P in (pwsh.exe) do set "TT_PWSH=%%~$PATH:P"
if not defined TT_PWSH if exist "%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\native\powershell\pwsh.exe" set "TT_PWSH=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\native\powershell\pwsh.exe"
if not defined TT_PWSH (
  echo PowerShell 7 required. Please read README.md.
  if not defined TT_NONINTERACTIVE pause
  exit /b 1
)
"%TT_PWSH%" -NoLogo -NoProfile -File "%~dp0scripts\demo.ps1" -Action start %*
if errorlevel 1 (
  echo See README.md for troubleshooting.
  if not defined TT_NONINTERACTIVE pause
  exit /b 1
)
if /I "start"=="check" if not defined TT_NONINTERACTIVE pause
