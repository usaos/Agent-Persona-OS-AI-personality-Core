@echo off
setlocal enabledelayedexpansion

echo ============================================================
echo  Agent-Persona OS AI Personality Core - Windows Installer
echo ============================================================
echo.

where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Python not found. Please install Python 3.10+ and add to PATH
    pause
    exit /b 1
)

for /f "tokens=2" %%I in ('python --version 2^>^&1') do set PY_VER=%%I
echo [OK] Detected Python %PY_VER%
echo.

echo Installing package and dependencies...
pip install -e . -q

if %errorlevel% neq 0 (
    echo [ERROR] Installation failed
    pause
    exit /b 1
)

if not exist ".env" (
    copy .env.example .env
    echo [OK] Created .env configuration file
)

echo.
echo ============================================================
echo  Installation Complete!
echo.
echo  Quick Start:
echo     1. Run quickstart.bat  (zero-config demo)
echo     2. Or run: persona init
echo     3. Then run: persona web
echo.
echo  Data stored in .\persona_data directory
echo ============================================================
pause
