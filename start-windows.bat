@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo First-time setup required. Run the PowerShell commands in README.md.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m filelocator
if errorlevel 1 pause
