@echo off
setlocal
 title PRINTER-TAB - Diagnostico
 echo PRINTER-TAB - Diagnostico de arranque
 echo Esta ventana permanecera abierta al terminar.
 echo.
 if not exist "%~dp0Diagnostico-PRINTER-TAB.ps1" goto :missing
 set "PT_DIAG_DIR=%TEMP%\PRINTER-TAB-Diagnostico-%RANDOM%-%RANDOM%"
 mkdir "%PT_DIAG_DIR%" 2>nul
 if not exist "%PT_DIAG_DIR%\" goto :foldererror
 set "PT_DIAG_PS=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
 if not exist "%PT_DIAG_PS%" goto :nopowershell
 set "PT_DIAG_FLAGS="
 if /i "%~1"=="--prueba" set "PT_DIAG_FLAGS=-NoLaunch"
 echo Revisando archivos y errores de Windows. Espera unos segundos...
 "%PT_DIAG_PS%" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Diagnostico-PRINTER-TAB.ps1" -NoOpen %PT_DIAG_FLAGS% -ReportPath "%PT_DIAG_DIR%\Reporte.txt" >"%PT_DIAG_DIR%\Inicio.txt" 2>&1
 set "PT_DIAG_RESULT=%ERRORLEVEL%"
 echo.
 echo Resultado del diagnostico: %PT_DIAG_RESULT%
 type "%PT_DIAG_DIR%\Inicio.txt"
 echo.
 echo Archivos de diagnostico:
 echo %PT_DIAG_DIR%
 if exist "%PT_DIAG_DIR%\Reporte.txt" goto :report
 echo No se pudo completar el reporte. El error quedo en Inicio.txt.
 if /i not "%~1"=="--prueba" start "" "%SystemRoot%\System32\notepad.exe" "%PT_DIAG_DIR%\Inicio.txt"
 goto :done
:report
 if /i not "%~1"=="--prueba" start "" "%SystemRoot%\System32\notepad.exe" "%PT_DIAG_DIR%\Reporte.txt"
 goto :done
:missing
 echo FALTA Diagnostico-PRINTER-TAB.ps1 en esta carpeta.
 echo Extrae TODOS los archivos del ZIP antes de abrir este diagnostico.
 goto :done
:nopowershell
 echo No se encontro Windows PowerShell:
 echo %PT_DIAG_PS%
 goto :done
:foldererror
 echo No se pudo crear la carpeta de reporte en TEMP.
 echo %PT_DIAG_DIR%
:done
 echo.
 echo Comparte el reporte o una foto del texto de esta ventana.
 echo Pulsa una tecla cuando quieras cerrar esta ventana.
 pause >nul
 endlocal
