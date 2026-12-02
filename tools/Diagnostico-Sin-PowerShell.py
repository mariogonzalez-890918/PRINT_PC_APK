"""Local startup diagnosis using bundled Python and wevtutil, never PowerShell."""
import argparse
import csv
import io
import os
from pathlib import Path
import subprocess
import sys
import time
import xml.etree.ElementTree as ET


def run(command, timeout=15):
    try:
        p=subprocess.run(command,capture_output=True,timeout=timeout,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        return p.returncode,p.stdout,p.stderr
    except Exception as error:
        return None,b'',str(error).encode('utf-8',errors='replace')


def text(data):
    if data.startswith((b'\xff\xfe',b'\xfe\xff')):return data.decode('utf-16',errors='replace')
    return data.decode('utf-8',errors='replace')


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--report',type=Path,required=True);parser.add_argument('--no-launch',action='store_true');args=parser.parse_args()
    lines=['PRINTER-TAB - Diagnostico v3 SIN POWERSHELL',time.strftime('%Y-%m-%d %H:%M:%S'),'Reporte local: no se envia automaticamente. No se leen cuentas, codigos ni documentos.']
    install=Path(os.environ['LOCALAPPDATA'])/'Programs'/'PRINTER-TAB'
    lines.extend(['Instalacion de este usuario: '+str(install),'Python usado: '+sys.version])
    def probe(label,command):
        code,out,err=run(command)
        lines.extend([label+': codigo '+str(code)+' (0x%08X)'%(code&0xffffffff) if code is not None else label+': no se ejecuto',text(out)[:12000],text(err)[:4000]])
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'SOFTWARE\Microsoft\Windows NT\CurrentVersion') as key:
            for name in ('ProductName','DisplayVersion','CurrentBuildNumber','UBR'):
                try:lines.append(name+': '+str(winreg.QueryValueEx(key,name)[0]))
                except OSError:pass
    except Exception as error:lines.append('Consulta Windows: '+str(error))
    for name in ('PRINTER-TAB.exe','pc/app.ico','pc/app.png','pc/main.py','runtime/python.exe','runtime/python313.dll','runtime/vcruntime140.dll','runtime/vcruntime140_1.dll'):
        try:lines.append(name+': '+str((install/name).stat().st_size)+' bytes')
        except OSError as error:lines.append(name+': '+str(error))
    system=Path(os.environ['SystemRoot'])/'System32'
    probe('.NET Framework', [str(system/'reg.exe'),'query',r'HKLM\SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full','/v','Release'])
    probe('Dependencias Python (sin leer configuracion)',[sys.executable,'-I','-c','import sys; sys.path.insert(0,sys.argv[1]); import hub,agent; import PIL,openpyxl; print("Modulos: OK")',str(install/'pc')])
    exe=install/'PRINTER-TAB.exe'
    if not args.no_launch and exe.is_file():
        code,out,err=run([str(system/'tasklist.exe'),'/FI','IMAGENAME eq PRINTER-TAB.exe','/FO','CSV','/NH'])
        active=any(row and row[0].casefold()=='printer-tab.exe' for row in csv.reader(io.StringIO(text(out)))) if code==0 else False
        if code!=0:lines.append('No se pudo verificar si el panel esta abierto. No se lanzo otro panel. '+text(err))
        elif active:lines.append('PRINTER-TAB ya aparece activo. Revisa la bandeja junto al reloj. No se abrio otro panel.')
        else:
            try:
                p=subprocess.Popen([str(exe)],cwd=install,close_fds=True)
                try:
                    code=p.wait(timeout=8)
                    lines.append('Panel termino: codigo '+str(code)+' (0x%08X)'%(code&0xffffffff))
                except subprocess.TimeoutExpired:lines.append('Panel sigue activo despues de 8 s. No se detuvo ni se iniciaron servicios.')
            except OSError as error:lines.append('Error al abrir el panel: '+repr(error))
    lines.append('Eventos de arranque de PRINTER-TAB (maximo 6, ultimas 24 horas):')
    code,out,err=run([str(system/'wevtutil.exe'),'qe','Application','/q:*[System[(EventID=1000 or EventID=1001 or EventID=1026) and TimeCreated[timediff(@SystemTime) <= 86400000]]]','/rd:true','/c:150','/f:xml','/e:Events','/uni:true'])
    if code!=0:lines.append('No se pudo consultar Application: '+text(err))
    else:
        try:
            events=ET.fromstring(text(out));count=0
            for event in events:
                content='\n'.join(value.strip() for value in event.itertext() if value.strip())
                if 'printer-tab' not in content.casefold():continue
                lines.append(content[:12000]);count+=1
                if count>=6:break
            if not count:lines.append('No hay eventos coincidentes accesibles. No implica que la aplicacion haya abierto correctamente.')
        except Exception as error:lines.append('No se pudo interpretar el registro: '+str(error))
    args.report.write_text('\n\n'.join(lines),encoding='utf-8-sig')
    print('Reporte creado: '+str(args.report))


if __name__=='__main__':main()
