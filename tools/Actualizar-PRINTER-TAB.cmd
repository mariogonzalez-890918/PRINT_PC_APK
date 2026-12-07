@echo off
setlocal
title PRINTER-TAB - Actualizacion compatible
rem Usa solamente los instaladores que acompanian este kit oficial.
set "pt_arch=x86"
if /I "%PROCESSOR_ARCHITECTURE%"=="AMD64" set "pt_arch=x64"
if /I "%PROCESSOR_ARCHITEW6432%"=="AMD64" set "pt_arch=x64"
set "pt_version="
for /f "tokens=2 delims=[]" %%v in ('ver') do set "pt_version=%%v"
set "pt_installer=PRINTER-TAB-Instalador-0.8.3-x86.exe"
if "%pt_arch%"=="x64" set "pt_installer=PRINTER-TAB-Instalador-0.8.3.exe"
if /I "%PROCESSOR_ARCHITECTURE%"=="ARM64" goto unsupported
if /I "%PROCESSOR_ARCHITEW6432%"=="ARM64" goto unsupported
echo %pt_version% | find "5.1." >nul
if not errorlevel 1 set "pt_installer=PRINTER-TAB-Instalador-0.8.3-XP-x86.exe"
echo %pt_version% | find "5.2." >nul
if not errorlevel 1 set "pt_installer=PRINTER-TAB-Instalador-0.8.3-XP-x86.exe"
echo %pt_version% | find "6.1." >nul
if not errorlevel 1 set "pt_installer=PRINTER-TAB-Instalador-0.8.3-Windows7-x86.exe"
echo %pt_version% | find "6.0." >nul
if not errorlevel 1 goto unsupported
echo %pt_version% | find "6.2." >nul
if not errorlevel 1 set "pt_installer=PRINTER-TAB-Instalador-0.8.3-Windows7-x86.exe"
echo Sistema: %pt_version% - %pt_arch%
echo Paquete: %pt_installer%
echo Cierra PRINTER-TAB antes de continuar. No se borraran tus datos.
if not exist "%~dp0%pt_installer%" goto missing
pause
start "" /wait "%~dp0%pt_installer%"
echo Instalador finalizado. Abre PRINTER-TAB y comprueba la conexion.
pause
exit /b 0
:missing
echo Falta el instalador. Extrae TODO el kit ZIP en una misma carpeta.
pause
exit /b 1
:unsupported
echo Este sistema requiere validacion especifica. No se ejecutara otro paquete.
pause
exit /b 2
