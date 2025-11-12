@echo off
title captcha
color 0A

echo ============================================================
echo    captcha - Backend Server
echo ============================================================
echo.
echo Starting server...
echo.

cd /d "%~dp0"

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.7+ from python.org
    pause
    exit /b 1
)

REM Check if dependencies are installed
python -c "import flask" >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies...
    pip install -r requirements.txt
    echo.
)

REM Start the server
echo ============================================================
echo Server is starting...
echo.
echo You can now:
echo   - Register at: http://localhost:5000/register
echo   - Login at: http://localhost:5000/login
echo.
echo Press Ctrl+C to stop the server
echo ============================================================
echo.

python app.py

pause
