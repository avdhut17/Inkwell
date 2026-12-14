@echo off
title InkWell Dev Mode
cd /d "%~dp0"

echo Starting InkWell in DEVELOPMENT mode with hot reload...
echo.

echo Starting Backend (port 5000) with auto-reload...
start "InkWell Backend Dev" cmd /k "cd /d "%~dp0\backend" && python -m uvicorn app.main:app --host 127.0.0.1 --port 5000 --reload"

echo Waiting for backend...
timeout /t 3 >nul

echo Starting Frontend (port 5173) with Vite HMR...
start "InkWell Frontend Dev" cmd /k "cd /d "%~dp0\frontend" && npm run dev"

echo.
echo ========================================
echo InkWell DEV MODE starting!
echo.
echo Frontend (with hot reload): http://127.0.0.1:5173
echo Backend API (with reload):  http://127.0.0.1:5000
echo.
echo Two console windows will open - keep them running.
echo Changes to code will auto-reload in browser.
echo ========================================
pause