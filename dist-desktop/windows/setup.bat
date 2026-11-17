@echo off
setlocal
title OMNIFORGE Studio Setup

echo ========================================================
echo   OMNIFORGE Studio - Windows Installer
echo ========================================================
echo.

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Install-OMNIFORGE.ps1"

echo.
pause
endlocal
