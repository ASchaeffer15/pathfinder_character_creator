@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ========================================================
echo   Pathfinder 2e Character Forge ^& AI Studio (Docker)
echo ========================================================

if not exist ".env" (
    if exist ".env.example" (
        copy /Y ".env.example" ".env" >nul
        echo [*] Created default .env from .env.example (edit .env to change AI_MODE, PORT, or HF_TOKEN).
    )
)

set "AI_MODE=standard"
set "PORT=8000"

if exist ".env" (
    for /f "usebackq eol=# tokens=1,* delims==" %%A in (".env") do (
        set "KEY=%%~A"
        set "VAL=%%~B"
        if /I "!KEY!"=="AI_MODE" if not "!VAL!"=="" set "AI_MODE=!VAL!"
        if /I "!KEY!"=="PORT" if not "!VAL!"=="" set "PORT=!VAL!"
    )
)

echo [*] Active AI_MODE : !AI_MODE!
echo [*] Web UI URL     : http://localhost:!PORT!

if /I "!AI_MODE!"=="gpu" (
    set "INSTALL_AI=true"
    echo [*] Launching with local AI packages + NVIDIA GPU passthrough...
    docker compose -f docker-compose.yml -f docker-compose.gpu.yml up --build
) else if /I "!AI_MODE!"=="cpu" (
    set "INSTALL_AI=true"
    echo [*] Launching with local AI packages (CPU Mode)...
    docker compose -f docker-compose.yml up --build
) else (
    set "INSTALL_AI=false"
    echo [*] Launching in lightweight Standard Mode (Zero-Latency PF2e Engine + RAG)...
    docker compose -f docker-compose.yml up --build
)

pause
