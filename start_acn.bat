@echo off
setlocal
cd /d "%~dp0"
echo ===================================
echo   ACN v7.1 - Academic Chemistry Network
echo ===================================
echo.
echo Installing dependencies...
python -m pip install -r requirements.txt
echo.
echo Starting ACN v7.1...
python run.py
pause
