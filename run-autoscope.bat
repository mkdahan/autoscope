@echo off
setlocal
cd /d "%~dp0"
title Autoscope
chcp 65001 >nul

echo.
echo  אוטוסקופ — בודק התקנות ומפעיל...
echo.

where powershell >nul 2>&1
if errorlevel 1 (
  echo PowerShell is required. This app supports Windows 10/11.
  echo If something failed, email mkdahan@gmail.com
  pause
  exit /b 1
)

set "AUTOSCOPE_PAUSE=1"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0run-autoscope.ps1" %*
set "ERR=%ERRORLEVEL%"
if not "%ERR%"=="0" (
  echo.
  echo Startup failed. Details are above.
  echo Developer: mkdahan@gmail.com
  pause
)
endlocal
exit /b %ERR%
