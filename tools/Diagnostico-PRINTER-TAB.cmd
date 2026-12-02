@echo off
title PRINTER-TAB - Diagnostico
echo Revisando PRINTER-TAB. No cierres esta ventana...
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Diagnostico-PRINTER-TAB.ps1"
if errorlevel 1 pause
