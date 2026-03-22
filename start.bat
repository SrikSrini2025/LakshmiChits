@echo off
echo ==========================================
echo   Lakshmi Chits - Stock Intelligence
echo   Starting server...
echo ==========================================
echo.

cd /d "%~dp0"

REM Check if requirements are installed
python -c "import fastapi" 2>nul
if errorlevel 1 (
    echo Installing Python dependencies...
    pip install -r requirements.txt
)

echo.
echo Starting Lakshmi Chits on http://localhost:8000
echo Press Ctrl+C to stop.
echo.

python -m backend.main
