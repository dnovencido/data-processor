@echo off
title Data Processor Installer
echo ===============================
echo Data Processor Application
echo Installing Dependencies...
echo ===============================

:: Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8 or later from https://python.org
    pause
    exit /b 1
)

:: Install requirements
echo Installing Python dependencies...
pip install -r requirements.txt

if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

echo.
echo ===============================
echo Installation Completed!
echo You can now run the application
echo ===============================
echo.
echo To start the application:
echo   - Double-click start.bat OR
echo   - Run: python run.py
echo.
pause