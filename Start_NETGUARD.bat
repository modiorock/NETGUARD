@echo off
title NETGUARD
cd /d "%~dp0"

if not exist ".venv\Scripts\streamlit.exe" (
    echo Please run Install_NETGUARD.bat first.
    pause
    exit /b 1
)

".venv\Scripts\streamlit.exe" run netguard_dashboard.py
pause
