@echo off
echo ================================================
echo   Supply Chain AI - Quick Start
echo ================================================
echo.

echo [1/3] Checking Python installation...
python --version
if errorlevel 1 (
    echo ERROR: Python not found! Please install Python 3.9+
    pause
    exit /b 1
)
echo.

echo [2/3] Installing dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)
echo.

echo [3/3] Starting server...
echo.
echo ================================================
echo   Server starting...
echo   Open: http://localhost:8002
echo   Press Ctrl+C to stop
echo ================================================
echo.

python server.py

pause
