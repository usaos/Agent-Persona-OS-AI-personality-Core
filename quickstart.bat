@echo off

echo ===================================
echo  Agent-Persona OS - Quick Start
echo ===================================
echo.

where persona >nul 2>nul
if %errorlevel% neq 0 (
    echo Installing dependencies...
    pip install -e . -q
)

if not exist ".\persona_data\CORE" (
    echo Creating default demo persona...
    persona init --mode minimal
)

echo.
echo Starting web dashboard...
echo URL: http://127.0.0.1:8765
echo Press Ctrl+C to stop
echo.

persona web
