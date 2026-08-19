@echo off
setlocal
cd /d "%~dp0"
title Autoscope

rem ASCII only in this file: cmd.exe corrupts UTF-8 Hebrew and may run a letter as a command.
rem Windows Terminal renders Hebrew correctly; classic cmd.exe reverses it.
if not defined WT_SESSION (
  where wt >nul 2>&1
  if not errorlevel 1 (
    set "AUTOSCOPE_PAUSE=1"
    start "" wt -d "%~dp0." -- powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0run-autoscope.ps1" %*
    exit /b 0
  )
)

where powershell >nul 2>&1
if errorlevel 1 (
  echo PowerShell is required. Windows 10/11 is supported.
  echo If this failed, email mkdahan@gmail.com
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
