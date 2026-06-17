@echo off
title Creating Installer
echo Creating Windows Installer...
echo.

:: Check if Inno Setup is installed
if not exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" (
    echo Inno Setup not found!
    echo Please install Inno Setup from: https://jrsoftware.org/isdl.php
    echo.
    echo Alternative: Just distribute the EXE file from dist folder
    pause
    exit /b 1
)

:: Compile the installer script
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer_script.iss

if errorlevel 1 (
    echo ERROR: Installer creation failed!
    pause
    exit /b 1
)

echo.
echo Installer created successfully!
echo.
pause