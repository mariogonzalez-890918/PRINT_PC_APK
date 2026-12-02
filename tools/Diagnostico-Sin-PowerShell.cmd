@echo off
setlocal
title PRINTER-TAB - Diagnostico SIN PowerShell
echo PRINTER-TAB - Diagnostico v3 SIN POWERSHELL
echo Esta ventana no se cerrara hasta que pulses una tecla.
set "PT_DIAG_DIR=%TEMP%\PRINTER-TAB-Diagnostico-v3-%RANDOM%-%RANDOM%"
mkdir "%PT_DIAG_DIR%" 2>nul
if not exist "%PT_DIAG_DIR%\" goto :foldererror
set "PT_DIAG_ROOT=%LOCALAPPDATA%\Programs\PRINTER-TAB"
set "PT_DIAG_PY=%PT_DIAG_ROOT%\runtime\python.exe"
echo Revisando la instalacion del usuario y el runtime...
ver >"%PT_DIAG_DIR%\Inicio.txt" 2>&1
echo Instalacion: %PT_DIAG_ROOT%>>"%PT_DIAG_DIR%\Inicio.txt"
reg.exe query "HKLM\SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full" /v Release >>"%PT_DIAG_DIR%\Inicio.txt" 2>&1
dir /b /a:-d "%PT_DIAG_ROOT%\PRINTER-TAB.exe" >>"%PT_DIAG_DIR%\Inicio.txt" 2>&1
if not exist "%PT_DIAG_PY%" goto :missingpython
"%PT_DIAG_PY%" --version >>"%PT_DIAG_DIR%\Inicio.txt" 2>&1
set "PT_DIAG_RESULT=%ERRORLEVEL%"
echo Codigo al abrir Python: %PT_DIAG_RESULT% >>"%PT_DIAG_DIR%\Inicio.txt"
if not "%PT_DIAG_RESULT%"=="0" goto :failed
if not exist "%~dp0Diagnostico-Sin-PowerShell.py" goto :missingscript
set "PT_DIAG_FLAGS="
if /i "%~1"=="--prueba" set "PT_DIAG_FLAGS=--no-launch"
"%PT_DIAG_PY%" -I -X utf8 "%~dp0Diagnostico-Sin-PowerShell.py" %PT_DIAG_FLAGS% --report "%PT_DIAG_DIR%\Reporte.txt" >>"%PT_DIAG_DIR%\Inicio.txt" 2>&1
set "PT_DIAG_RESULT=%ERRORLEVEL%"
echo Codigo del diagnostico Python: %PT_DIAG_RESULT% >>"%PT_DIAG_DIR%\Inicio.txt"
if exist "%PT_DIAG_DIR%\Reporte.txt" goto :report
goto :failed
:missingpython
echo No se encontro Python de PRINTER-TAB en este usuario.>>"%PT_DIAG_DIR%\Inicio.txt"
goto :failed
:missingscript
echo Falta Diagnostico-Sin-PowerShell.py. Extrae TODO el ZIP.>>"%PT_DIAG_DIR%\Inicio.txt"
goto :failed
:failed
type "%PT_DIAG_DIR%\Inicio.txt"
if /i not "%~1"=="--prueba" start "" "%SystemRoot%\System32\notepad.exe" "%PT_DIAG_DIR%\Inicio.txt"
goto :location
:report
type "%PT_DIAG_DIR%\Inicio.txt"
if /i not "%~1"=="--prueba" start "" "%SystemRoot%\System32\notepad.exe" "%PT_DIAG_DIR%\Reporte.txt"
:location
echo.
echo Comparte Reporte.txt; si no existe, comparte Inicio.txt o una foto.
echo Carpeta: %PT_DIAG_DIR%
goto :done
:foldererror
echo No se pudo escribir en TEMP. Comparte una foto de este mensaje.
:done
echo.
echo Pulsa una tecla para cerrar.
pause >nul
endlocal
