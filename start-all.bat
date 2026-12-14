@echo off
title InkWell - All Services
cd /d "%~dp0"

echo Starting InkWell Backend on port 5001...
start "InkWell Backend" cmd /k "cd /d "%~dp0\backend" && python -m uvicorn app.main:app --host 127.0.0.1 --port 5001"

echo Waiting for backend to start...
timeout /t 5 >nul

echo Starting InkWell Frontend on port 3000...
start "InkWell Frontend" cmd /k "cd /d "%~dp0\frontend" && npm run build && node server.js"

echo.
echo ========================================
echo InkWell is starting up!
echo.
echo Frontend (Journal UI):  http://127.0.0.1:3000
echo Backend API:            http://127.0.0.1:5001
echo.
echo Two console windows will open - keep them running.
echo Close them to stop the services.
echo ========================================
pause