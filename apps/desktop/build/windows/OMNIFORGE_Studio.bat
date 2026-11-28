@echo off
setlocal
title OMNIFORGE Studio

set "SCRIPT_DIR=%~dp0"
if exist "%SCRIPT_DIR%..\..\packages" (
    set "PROJECT_ROOT=%SCRIPT_DIR%..\..\"
) else (
    set "PROJECT_ROOT=%SCRIPT_DIR%"
)
cd /d "%PROJECT_ROOT%"

set "PYTHONPATH=%CD%\packages\agent-engine;%CD%\packages\ai-engine;%CD%\packages\core-engine;%CD%\packages\shared;%CD%\packages\connectors;%CD%\packages\plugins"

if exist "%CD%\.venv\Scripts\python.exe" (
    "%CD%\.venv\Scripts\python.exe" "apps\desktop\desktop_launcher.py" %*
    goto :eof
)

where python >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    if exist "%CD%\requirements.txt" (
        echo [OMNIFORGE] Setting up virtual environment and installing dependencies...
        python -m venv "%CD%\.venv"
        "%CD%\.venv\Scripts\python.exe" -m pip install --upgrade pip >nul 2>nul
        "%CD%\.venv\Scripts\python.exe" -m pip install -r "%CD%\requirements.txt"
        "%CD%\.venv\Scripts\python.exe" "apps\desktop\desktop_launcher.py" %*
        goto :eof
    )
    python "apps\desktop\desktop_launcher.py" %*
    goto :eof
)

if exist "%CD%\omniforge-sidecar.exe" (
    echo [OMNIFORGE] Starting bundled sidecar binary without host Python...
    start /b "" "%CD%\omniforge-sidecar.exe" --headless --port 8484 --token web-dev-preview-token --workspace "%CD%"
    if exist "%CD%\apps\web\dist" (
        python -m http.server 3000 -d "%CD%\apps\web\dist" >nul 2>nul
    ) else (
        python -m http.server 3000 -d "%CD%\docs" >nul 2>nul
    )
    goto :eof
)

echo [ERROR] Python 3.10+ or bundled OMNIFORGE installer is required.
pause
exit /b 1
endlocal
