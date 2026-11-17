@echo off
setlocal
title OMNIFORGE Studio Launcher

echo ========================================================
echo   OMNIFORGE Studio - Autonomous AI Engineering Platform
echo ========================================================
echo.

set "SCRIPT_DIR=%~dp0"
set "PROJECT_ROOT=%SCRIPT_DIR%..\..\"
cd /d "%PROJECT_ROOT%"

:: Check if Python is available
where python >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    if exist "%USERPROFILE%\.platformio\penv\Scripts\python.exe" (
        set "PYTHON_EXE=%USERPROFILE%\.platformio\penv\Scripts\python.exe"
    ) else (
        echo [ERROR] Python 3.10+ was not found in your PATH.
        echo Please install Python from https://www.python.org/ or ensure it is in your PATH.
        pause
        exit /b 1
    )
) else (
    set "PYTHON_EXE=python"
)

echo Starting OMNIFORGE Studio Desktop Application...
"%PYTHON_EXE%" "apps\desktop\desktop_launcher.py" %*

endlocal
