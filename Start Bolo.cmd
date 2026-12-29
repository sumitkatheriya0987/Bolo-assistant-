@echo off
setlocal
cd /d "%~dp0Bolo" || exit /b 1
if /i "%~1"=="test" (
 python -B tests.py
 exit /b
)
where pythonw.exe >nul 2>&1
if errorlevel 1 (
 echo Install Python 3.10+ with Tk and add it to PATH.
 pause
 exit /b 1
)
start "" pythonw.exe -B "bolo.pyw"
