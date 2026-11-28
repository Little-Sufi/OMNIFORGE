@echo off
setlocal
set "PROJECT_ROOT=%~dp0..\..\.."
if exist "%~dp0packages" set "PROJECT_ROOT=%~dp0"
set "PYTHONPATH=%PROJECT_ROOT%\packages\agent-engine;%PROJECT_ROOT%\packages\ai-engine;%PROJECT_ROOT%\packages\core-engine;%PROJECT_ROOT%\packages\shared;%PROJECT_ROOT%\packages\connectors;%PROJECT_ROOT%\packages\plugins"
if exist "%PROJECT_ROOT%\.venv\Scripts\python.exe" (
    "%PROJECT_ROOT%\.venv\Scripts\python.exe" "%PROJECT_ROOT%\packages\agent-engine\omniforge_engine\cli.py" %*
) else (
    python "%PROJECT_ROOT%\packages\agent-engine\omniforge_engine\cli.py" %*
)
