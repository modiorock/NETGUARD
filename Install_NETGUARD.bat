@echo off
title NETGUARD Installer
cd /d "%~dp0"

echo =================================
echo       NETGUARD INSTALLER
echo =================================

where python >nul 2>&1
if errorlevel 1 (
    echo Python is not installed. Install Python 3.11 or newer first.
    pause
    exit /b 1
)

python -m venv .venv
if errorlevel 1 (
    echo Failed to create virtual environment.
    pause
    exit /b 1
)

call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt

if errorlevel 1 (
    echo Installation failed.
    pause
    exit /b 1
)

echo.
echo NETGUARD installation completed!
echo Run Start_NETGUARD.bat to launch.
pause
