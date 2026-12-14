@echo off
title InkWell Frontend
cd /d "%~dp0\frontend"

echo Building frontend...
npm run build
if errorlevel 1 goto :fail

echo Starting frontend server on http://127.0.0.1:3000 ...
echo (Keep this window open - close to stop the server)
echo.
node server.js
goto :eof

:fail
echo Build failed. Press any key to exit.
pause