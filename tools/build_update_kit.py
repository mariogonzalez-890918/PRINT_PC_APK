"""Small manual bootstrap kit for clients that cannot yet update themselves."""
import hashlib
from pathlib import Path
import sys
import zipfile
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'pc'))
from version import VERSION
names=['PRINTER-TAB-Instalador-'+VERSION+suffix+'.exe' for suffix in ('','-x86')]
command=f'''@echo off
setlocal
set "PT_SUFFIX=-x86"
if /I "%PROCESSOR_ARCHITECTURE%"=="AMD64" set "PT_SUFFIX="
if defined PROCESSOR_ARCHITEW6432 set "PT_SUFFIX="
set "PT_FILE=%~dp0PRINTER-TAB-Instalador-{VERSION}%PT_SUFFIX%.exe"
if not exist "%PT_FILE%" (
 echo Extrae TODO el ZIP antes de ejecutar esta herramienta.
 pause
 exit /b 1
)
echo PRINTER-TAB {VERSION} - Actualizacion de cliente Windows 10/11
echo Revisa primero que no haya impresiones pendientes.
start "" /wait "%PT_FILE%"
'''
with zipfile.ZipFile(root/'dist'/('PRINTER-TAB-Kit-Actualizacion-'+VERSION+'.zip'),'w',zipfile.ZIP_DEFLATED) as archive:
    checks=[]
    for name in names:
        file=root/'dist'/name;archive.write(file,name);checks.append(hashlib.sha256(file.read_bytes()).hexdigest()+'  '+name)
    archive.writestr('Actualizar-PRINTER-TAB.cmd',command.replace('\n','\r\n').encode('ascii'))
    archive.writestr('SHA256SUMS.txt','\n'.join(checks)+'\n')
    archive.write(root/('docs/PRINTER-TAB-'+VERSION+'.md'),'LEEME.md')
print('Kit de actualización '+VERSION+' preparado.')
