"""Read-only discovery and handoff to existing RealVNC. Never configures auth."""
import os,subprocess
from pathlib import Path

def find_program(kind):
    if kind not in ('Server','Viewer'):raise ValueError('Componente RealVNC inválido.')
    name='vncserver.exe' if kind=='Server' else 'vncviewer.exe'
    for variable in ('ProgramW6432','ProgramFiles','ProgramFiles(x86)'):
        folder=os.environ.get(variable)
        if folder:
            path=Path(folder)/'RealVNC'/('VNC '+kind)/name
            if path.is_file() and not path.is_symlink() and not path.parent.is_junction():return path
    raise ValueError('RealVNC '+kind+' no está instalado. Usa su instalador oficial; no se enviaron credenciales a otro visor.')

def inspect():
    try:find_program('Server')
    except ValueError:return {'detected':False,'authentication':'unknown'}
    mode='unknown'
    if os.name=='nt':
        import winreg
        for view in (winreg.KEY_WOW64_64KEY,winreg.KEY_WOW64_32KEY):
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'SOFTWARE\RealVNC\vncserver',0,winreg.KEY_QUERY_VALUE|view) as key:
                    value=winreg.QueryValueEx(key,'Authentication')[0]
                    if isinstance(value,str) and len(value)<=120:mode=value
                    break
            except OSError:pass
    return {'detected':True,'authentication':mode}

def launch(value):
    from native_support import addresses
    host,port=value['target'].rsplit(':',1);addresses([host])
    if int(port)!=5900:raise ValueError('Puerto RealVNC no admitido.')
    exe=find_program('Viewer')
    # Use the native viewer's normal policy, saved login, and SSO where already
    # configured. Never supply a guessed Windows/VNC password or weaken auth.
    subprocess.Popen([str(exe),host+'::'+port],cwd=exe.parent,close_fds=True)
    return {'ok':True,'message':'Se abrió RealVNC Viewer con tu configuración existente. PRINTER-TAB no solicita ni modifica la contraseña de Windows.'}
