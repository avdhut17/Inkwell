@echo off
title InkWell Launcher
cd /d "%~dp0"
echo 🖋️  Starting InkWell...
powershell -ExecutionPolicy Bypass -File "start.ps1"
pause