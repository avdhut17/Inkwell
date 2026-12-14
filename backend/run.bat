@echo off
title InkWell Backend
cd /d "%~dp0"
set "PY=C:\Users\ANUPAMA\AppData\Local\Programs\Python\Python312\python.exe"

echo Installing requirements...
"%PY%" -m pip install --user -r requirements.txt
if errorlevel 1 goto :fail

echo Verifying dependencies...
"%PY%" check_deps.py
if errorlevel 1 goto :fail

echo Starting InkWell backend on http://127.0.0.1:5001 ...
echo (Ctrl+C to stop)
"%PY%" -m uvicorn app.main:app --host 127.0.0.1 --port 5001
goto :eof

:fail
echo.
echo FAILED. If you see 'Access is denied', wait 30 seconds and run again
echo (antivirus intermittently locks python.exe on this machine).
pause
