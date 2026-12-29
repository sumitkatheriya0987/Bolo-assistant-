@echo off
cd /d "%~dp0Bolo" || exit /b 1
python setup_voice.py
if errorlevel 1 echo Setup incomplete. Check the internet connection and available disk space, then try again.
pause
