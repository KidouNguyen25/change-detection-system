@echo off
title NDVI Change installer
mode con: cols=140 lines=50
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %*
echo.
pause
