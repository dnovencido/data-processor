@echo off
title Building Data Processor Installer
echo ========================================
echo Building Data Processor for Windows
echo ========================================
echo.

:: Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found!
    echo Please install Python from https://python.org
    pause
    exit /b 1
)

:: Install required packages
echo Installing required packages...
pip install pyinstaller pandas openpyxl requests xlrd

:: Clean previous builds
echo Cleaning previous builds...
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"
if exist "*.spec" del /q "*.spec"

:: Build executable
echo Building executable...
pyinstaller --onefile --windowed --name "DataProcessor" --add-data "src;src" --add-data "config.py;." main.py

if errorlevel 1 (
    echo ERROR: Build failed!
    pause
    exit /b 1
)

echo.
echo ========================================
echo Build successful!
echo Executable created at: dist\DataProcessor.exe
echo ========================================
echo.
pause