@echo off
setlocal
cd /d "%~dp0"
echo ========================================================
echo   Pathfinder 2e Character Forge ^& AI Studio
echo ========================================================

where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Python 3.10+ was not found in PATH.
    echo Please install Python from https://www.python.org/downloads/ and check "Add Python to PATH".
    pause
    exit /b 1
)

if not exist venv\Scripts\python.exe (
    echo [*] First-time setup: Creating virtual environment...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
    echo [*] Installing lightweight Standard Mode dependencies...
    venv\Scripts\python.exe -m pip install --upgrade pip
    venv\Scripts\pip.exe install -r requirements.txt
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to install dependencies.
        pause
        exit /b 1
    )
)

call venv\Scripts\activate.bat
echo [*] Opening http://localhost:8000 in your browser shortly...
start "" "http://localhost:8000"
python run_app.py
pause
